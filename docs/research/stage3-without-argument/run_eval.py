"""Step 1 replay experiment for #410: do Stage 3 predicates follow Stage 2's argument?

Replays stored Stage 3 inputs from:
  1. #381 golden recordings (`tests/fixtures/luna_gate/goldens.tar.gz`)
  2. #381 D9 recordings (`tests/fixtures/luna_gate/d9.tar.gz`)
  3. #403 (`red001-deletion-integrity`), #398 (`red001-stage3-split`),
     and #404 (`lod003-stage3-predicates`) sealed panels (including the #385
     provenance replay `reg385__ru-cal-lookup__control__target`).

Evaluates the exact production Stage 3 predicates and thresholds across three input variants
at k = 2 per variant (no production code changes):
  - A (today):       candidate_finding = {rule, quote, reason, edit}
  - B (no argument): candidate_finding = {rule, quote}
  - C (blind):       candidate_finding = {rule}
For LOD002 `edit_logically_sound`, Variant B evaluates it with `{rule, quote, edit}` (edit only,
without reason), and Variant C omits it from the blind predicate call (reported separately).
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import tarfile
import tempfile
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import openai
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from brainlint.config import load_config  # noqa: E402
from brainlint.goals import MODEL as DECISIONS_MODEL  # noqa: E402
from brainlint.goals import DecisionsBackend, probability  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.models import Persona, Sentence  # noqa: E402
from brainlint.reader_decider import (  # noqa: E402
    STAGE3_MISCONCEPTION_PREDICATES,
    STAGE3_PREDICATES,
    STAGE3_PREFIX_CHARS,
    STAGE3_RED001_PREDICATES,
    STAGE3_RED002_PREDICATES,
    _code_after_map,
    _code_before_map,
    _format_prefix,
    _overlay_partitions,
)
from brainlint.sources import make_source, read_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402
from tests.quality_gate import (  # noqa: E402
    CORPUS,
    LUNA_D9_ARCHIVE,
    LUNA_GOLDENS_ARCHIVE,
    REFERENCE,
    measure,
)
from tests.quality_gate import (  # noqa: E402
    ROOT as TESTS_ROOT,
)

GATE_BLOCKER = 0.30
GATE_COVERED = 0.50
GATE_RESOLVED = 0.50
GATE_SOUND = 0.50

# gpt-6-luna pricing ($/1M tokens): input, cached_input, output
LUNA_RATES = (0.10, 0.01, 0.50)

DIAG_RE = re.compile(r"^For .+?, “(.*?)”: (.*?)(?: Edit: (.*))?$", re.DOTALL)


def _line_of(text: str, span: tuple[int, int]) -> int:
    return text.count("\n", 0, span[0]) + 1


def parse_diag_message(msg: str) -> tuple[str, str, str]:
    m = DIAG_RE.match(msg.strip())
    if not m:
        return "", msg.strip(), ""
    return (m.group(1) or "").strip(), (m.group(2) or "").strip(), (m.group(3) or "").strip()


def load_390_adjudication() -> tuple[
    dict[tuple[str, str, int, str], dict], dict[tuple[str, int, str], dict]
]:
    comb = json.loads(
        (ROOT / "docs/research/lod003-golden-fp/combined-adjudication.json").read_text(
            encoding="utf-8"
        )
    )
    golden_map: dict[tuple[str, str, int, str], dict] = {}
    for row in comb["golden_rows"]:
        key = (row["case_id"], row["persona"], int(row["line"]), row["quote"])
        golden_map[key] = row
    d9_map: dict[tuple[str, int, str], dict] = {}
    for row in comb["d9_rows"]:
        key = (row["doc_id"], int(row["line"]), row["quote"])
        d9_map[key] = row
    return golden_map, d9_map


def collect_golden_items(
    golden_390: dict[tuple[str, str, int, str], dict],
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    captured: list[tuple[str, dict[str, Any], list[dict[str, Any]], dict[str, float | None]]] = []
    orig = DecisionsBackend.answers

    def spy(self, body, names, desc):
        res = orig(self, body, names, desc)
        if desc.startswith("stage3 "):
            captured.append((desc, json.loads(body["input"]), body["questions"], res))
        return res

    DecisionsBackend.answers = spy
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with tarfile.open(LUNA_GOLDENS_ARCHIVE) as tf:
                tf.extractall(root, filter="data")
            for case_path in sorted((TESTS_ROOT / "golden").glob("*.yaml")):
                case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
                src = read_source(str(case_path.parent / case["text"]), "markdown")
                _, sents = split_source(src)
                sid_to_idx = {s.id: i + 1 for i, s in enumerate(sents)}
                sid_to_line = {s.id: _line_of(src.text, s.span) for s in sents}

                # Build expectation lookup by (persona, sentence_num)
                exp_by_ps: dict[tuple[str, int], dict[str, Any]] = {}
                for s_entry in case.get("sentences", []):
                    sn_base = int(s_entry["n"])
                    for p_id, p_exp in (s_entry.get("expect") or {}).items():
                        win = p_exp.get("window")
                        if win and len(win) == 2:
                            for sn_w in range(int(win[0]), int(win[1]) + 1):
                                exp_by_ps.setdefault((p_id, sn_w), p_exp)
                        exp_by_ps[(p_id, sn_base)] = p_exp

                cfg = load_config(
                    overrides={
                        "lang": case["language"],
                        "decider": "luna",
                        "concepts": case.get("concepts") or {},
                        "personas": case["personas"],
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(root / f"{case['id']}.json"),
                        },
                    }
                )
                start_i = len(captured)
                lint(src, cfg)
                for desc, s3_in, s3_qs, orig_probs in captured[start_i:]:
                    # desc: "stage3 gate for S3, novice"
                    m = re.match(r"stage3 gate for (\S+), (\S+)", desc)
                    sid = m.group(1) if m else ""
                    pid = m.group(2) if m else ""
                    sn = sid_to_idx.get(sid, 0)
                    line = sid_to_line.get(sid, 0)
                    cf = s3_in["candidate_finding"]
                    rule = cf["rule"]
                    quote = cf["quote"]

                    exp = exp_by_ps.get((pid, sn))
                    expected_rules = set()
                    if exp:
                        if exp.get("verdict"):
                            expected_rules.add(exp["verdict"])
                        for alt in exp.get("alternatives") or []:
                            expected_rules.add(alt)

                    adj = golden_390.get((case["id"], pid, line, quote))
                    if rule in expected_rules:
                        cohort = f"positive_{rule.lower()}"
                        label_source = "golden_key"
                    elif rule == "LOD003" and adj is not None:
                        fc = adj["final_class"]
                        if fc in ("not_a_term", "introduced_in_context"):
                            cohort = "genuine_fp_lod003"
                        elif fc in ("rule_competition", "key_predates_d14"):
                            cohort = "key_artifact_lod003"
                        else:
                            cohort = "uncertain_lod003"
                        label_source = f"adj_390:{fc}"
                    elif expected_rules == {"ok"} or not expected_rules:
                        cohort = f"other_fp_{rule.lower()}"
                        label_source = "golden_key_ok"
                    else:
                        cohort = f"wrong_rule_{rule.lower()}"
                        label_source = f"golden_expected:{sorted(expected_rules)}"

                    items.append(
                        {
                            "item_id": f"golden::{case['id']}::{pid}::{sid}::{rule}",
                            "source": "golden",
                            "doc_id": case["id"],
                            "persona": pid,
                            "sentence_id": sid,
                            "line": line,
                            "rule": rule,
                            "cohort": cohort,
                            "label_source": label_source,
                            "s3_input": s3_in,
                            "s3_questions": s3_qs,
                            "recorded_probs": orig_probs,
                        }
                    )
    finally:
        DecisionsBackend.answers = orig
    return items


def collect_d9_items(
    d9_390: dict[tuple[str, int, str], dict],
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    captured: list[tuple[str, dict[str, Any], list[dict[str, Any]], dict[str, float | None]]] = []
    orig = DecisionsBackend.answers

    def spy(self, body, names, desc):
        res = orig(self, body, names, desc)
        if desc.startswith("stage3 "):
            captured.append((desc, json.loads(body["input"]), body["questions"], res))
        return res

    DecisionsBackend.answers = spy
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d9_root = root / "d9"
            rec_root = root / "rec"
            d9_root.mkdir()
            rec_root.mkdir()
            with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
                tf.extractall(d9_root, filter="data")
            with tarfile.open(LUNA_D9_ARCHIVE) as tf:
                tf.extractall(rec_root, filter="data")

            for cfg_path in sorted((d9_root / "configs").glob("*.yaml")):
                doc_id = cfg_path.stem
                ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
                src = read_source(str(CORPUS / f"{doc_id}.md"), "markdown")
                _, sents = split_source(src)
                sid_to_line = {s.id: _line_of(src.text, s.span) for s in sents}
                sid_to_span = {s.id: s.span for s in sents}

                cfg = load_config(
                    str(cfg_path),
                    overrides={
                        "decider": "luna",
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(rec_root / f"{doc_id}.json"),
                        },
                        "rules": {
                            r: {"enabled": True}
                            for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")
                        },
                    },
                )
                start_i = len(captured)
                lint(src, cfg)

                for desc, s3_in, s3_qs, orig_probs in captured[start_i:]:
                    m = re.match(r"stage3 gate for (\S+), (\S+)", desc)
                    sid = m.group(1) if m else ""
                    pid = m.group(2) if m else ""
                    line = sid_to_line.get(sid, 0)
                    cf = s3_in["candidate_finding"]
                    rule = cf["rule"]
                    quote = cf["quote"]

                    # Check if this single warning matches any D9 mark
                    span = sid_to_span.get(sid, (0, 0))
                    fake_w = [
                        {
                            "rule_id": rule,
                            "line": line,
                            "start": span[0],
                            "end": span[1],
                            "message": f"{quote}: {cf['reason']}",
                        }
                    ]
                    matched, _ = measure(ann, fake_w, [])
                    is_mark_match = bool(matched["rule_line"] or matched["overlap"])

                    adj = d9_390.get((doc_id, line, quote))
                    if adj is not None:
                        util = adj["final_utility"]
                        if util in ("unnecessary", "harmful"):
                            cohort = "genuine_fp_lod003"
                            label_source = f"d9_390:{util}:{adj['final_class']}"
                        elif util == "helpful":
                            cohort = "positive_lod003"
                            label_source = f"d9_390:helpful:{adj['final_class']}"
                        else:
                            cohort = "disagreed_d9_lod003"
                            label_source = "d9_390:disagreed"
                    elif is_mark_match:
                        cohort = f"positive_{rule.lower()}"
                        label_source = "d9_mark"
                    else:
                        cohort = f"unlabeled_d9_{rule.lower()}"
                        label_source = "d9_unlabeled"

                    items.append(
                        {
                            "item_id": f"d9::{doc_id}::{pid}::{sid}::{rule}",
                            "source": "d9",
                            "doc_id": doc_id,
                            "persona": pid,
                            "sentence_id": sid,
                            "line": line,
                            "rule": rule,
                            "cohort": cohort,
                            "label_source": label_source,
                            "s3_input": s3_in,
                            "s3_questions": s3_qs,
                            "recorded_probs": orig_probs,
                        }
                    )
    finally:
        DecisionsBackend.answers = orig
    return items


def _build_panel_s3_input(
    lang: str,
    text: str,
    persona_dict: dict[str, Any],
    concepts: dict[str, Any],
    rule: str,
    line: int,
    quote: str,
    reason: str,
    edit: str,
) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    src = make_source("panel.md", text, "markdown")
    _, sents = split_source(src)
    p_full = {
        "load_ceiling": 2,
        "informativeness_floor": 0.15,
        **persona_dict,
        "audience": "primary",
    }
    cfg = load_config(
        overrides={
            "lang": lang,
            "decider": "luna",
            "concepts": concepts or {},
            "personas": [p_full],
        }
    )
    p_bundle = cfg.require_personas()
    persona: Persona = p_bundle.personas[0]
    known, familiar, unknown, _, _ = _overlay_partitions(persona, p_bundle.concepts)

    # Locate sentence matching line (prefer exact line + quote substring, fallback to line)
    target_idx = None
    for i, s in enumerate(sents):
        if _line_of(src.text, s.span) == line and (not quote or quote in s.text):
            target_idx = i
            break
    if target_idx is None:
        for i, s in enumerate(sents):
            if _line_of(src.text, s.span) == line:
                target_idx = i
                break
    if target_idx is None and quote:
        for i, s in enumerate(sents):
            if quote in s.text:
                target_idx = i
                break
    if target_idx is None:
        target_idx = min(
            range(len(sents)), key=lambda i: abs(_line_of(src.text, sents[i].span) - line)
        )

    sent: Sentence = sents[target_idx]

    class _DummyStep:
        def __init__(self, s: Sentence):
            self.sentence = s

    dummy_steps = [_DummyStep(s) for s in sents]
    code_before_map = _code_before_map(dummy_steps, src.code_blocks, src.text)
    code_after_map = _code_after_map(dummy_steps, src.code_blocks, src.text)

    lookahead = cfg.windows.late_resolution_sentences
    earlier_ctx = _format_prefix(sents[:target_idx], STAGE3_PREFIX_CHARS)
    next_sents = [
        s for s in sents[target_idx + 1 : target_idx + 1 + lookahead] if s.section == sent.section
    ]
    next_ctx = [f"{s.id}: {s.text}" for s in next_sents]
    code_after = code_after_map.get(sent.id, [])
    has_lookahead = bool(next_ctx or code_after)

    s3_input: dict[str, Any] = {
        "language": lang,
        "reader": {
            "stereotype": persona.stereotype,
            "goal": persona.goal,
            "explicit_known": known,
            "explicit_heard_of_only": familiar,
            "explicit_unknown": unknown,
            "active_misconceptions": [
                {"id": m.id, "belief": m.text} for m in persona.misconceptions
            ],
        },
        "earlier_context": earlier_ctx,
        "code_before": code_before_map.get(sent.id, []),
        "current_sentence": sent.text,
        "immediate_next_sentences": next_ctx,
        "code_after": code_after,
        "candidate_finding": {
            "rule": rule,
            "quote": quote or sent.text,
            "reason": reason,
            "edit": edit,
        },
    }
    if sent.protected_table_entry and src.text:
        r_lo = src.text.rfind("\n", 0, sent.span[0]) + 1
        r_hi = src.text.find("\n", sent.span[0])
        cand_row = src.text[r_lo : (r_hi if r_hi != -1 else len(src.text))].strip()
        if "|" in cand_row:
            s3_input["table_row"] = cand_row

    if rule == "RED001":
        sec_after_sents = [s for s in sents[target_idx + 1 :] if s.section == sent.section]
        sec_after_code: list[str] = []
        for s_after in (sent, *sec_after_sents):
            sec_after_code.extend(code_after_map.get(s_after.id, []))
        s3_input["section_after_sentence"] = [f"{s.id}: {s.text}" for s in sec_after_sents]
        s3_input["code_after_sentence"] = sec_after_code
        s3_qs = [
            {"type": "predicate", "name": name, "instructions": instr}
            for name, instr in STAGE3_RED001_PREDICATES.items()
        ]
    elif rule == "RED002":
        s3_qs = [
            {"type": "predicate", "name": name, "instructions": instr}
            for name, instr in STAGE3_RED002_PREDICATES.items()
        ]
    elif rule == "MIS001":
        s3_qs = [
            {"type": "predicate", "name": name, "instructions": instr}
            for name, instr in STAGE3_MISCONCEPTION_PREDICATES.items()
            if name != "not_resolved_immediately" or has_lookahead
        ]
    else:
        s3_qs = [
            {"type": "predicate", "name": name, "instructions": instr}
            for name, instr in STAGE3_PREDICATES.items()
            if (name != "not_resolved_immediately" or has_lookahead)
            and (name != "edit_logically_sound" or rule == "LOD002")
            and (
                name not in ("edit_resolves_term", "edit_consistent_with_text") or rule == "LOD003"
            )
        ]
    return s3_input, s3_qs, sent.id


def collect_panel_items() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    p385 = json.loads(
        (ROOT / "docs/research/red001-stage3-calibration/panel.json").read_text(encoding="utf-8")
    )
    t385 = next(t for t in p385["topics"] if t["id"] == "ru-cal-lookup")
    p_target_385 = next(p for p in t385["personas"] if p["id"] == "target")

    studies = [
        ("p403", ROOT / "docs/research/red001-deletion-integrity"),
        ("p398", ROOT / "docs/research/red001-stage3-split"),
        ("p404", ROOT / "docs/research/lod003-stage3-predicates"),
    ]
    seen_keys: set[tuple[str, str, str, int, str]] = set()

    for study_tag, sdir in studies:
        panel = json.loads((sdir / "panel.json").read_text(encoding="utf-8"))
        key = json.loads((sdir / "panel-key.json").read_text(encoding="utf-8"))
        res = json.loads((sdir / "sealed-results.json").read_text(encoding="utf-8"))

        # Map rid -> (topic, variant_name, persona_dict)
        rid_meta: dict[str, tuple[dict, str, dict]] = {}
        for topic in panel["topics"]:
            p_by_id = {p["id"]: p for p in topic["personas"]}
            for vname in topic["variants"]:
                for pid, pdict in p_by_id.items():
                    rid_meta[f"{topic['id']}__{vname}__{pid}"] = (topic, vname, pdict)
        rid_meta["reg385__ru-cal-lookup__control__target"] = (t385, "control", p_target_385)

        for arm in ("before_passes", "after_passes"):
            for run in res["runs"].get(arm, []):
                for rid, entry in run.items():
                    if rid not in rid_meta:
                        continue
                    topic, vname, pdict = rid_meta[rid]
                    vval = topic["variants"][vname]
                    text = vval["text"] if isinstance(vval, dict) else str(vval)
                    concepts = topic.get("concepts") or {}
                    lang = topic["lang"]

                    for diag in entry.get("diagnostics", []):
                        rule = diag["rule_id"]
                        line = int(diag["line"])
                        quote, reason, edit = parse_diag_message(diag["message"])
                        dedup = (study_tag, rid, rule, line, quote)
                        if dedup in seen_keys:
                            continue
                        seen_keys.add(dedup)

                        # Classify ground truth from locked panel-key.json
                        if rid == "reg385__ru-cal-lookup__control__target":
                            cohort = (
                                "harmful_red001" if rule == "RED001" else f"other_fp_{rule.lower()}"
                            )
                            label_source = "reg385_provenance_control"
                        else:
                            kentry = key.get(rid)
                            if kentry is None:
                                continue
                            expect = kentry.get("expect", "")
                            exp_rule = kentry.get("rule") or (
                                expect if expect not in ("none", "finding", "") else None
                            )
                            exp_line = kentry.get("line")
                            harmful_lines = set(kentry.get("harmful_if_deleted_lines") or [])

                            if expect == "none":
                                if rule == "RED001":
                                    cohort = "harmful_red001"
                                elif rule == "LOD003":
                                    cohort = "genuine_fp_lod003"
                                else:
                                    cohort = f"other_fp_{rule.lower()}"
                                label_source = f"{study_tag}_key:none:{kentry.get('category', '')}"
                            elif rule == "RED001" and line in harmful_lines:
                                cohort = "harmful_red001"
                                label_source = f"{study_tag}_key:harmful_line"
                            elif exp_rule == rule and (
                                exp_line is None or abs(line - int(exp_line)) <= 1
                            ):
                                cohort = f"positive_{rule.lower()}"
                                label_source = (
                                    f"{study_tag}_key:{rule}:{kentry.get('category', '')}"
                                )
                            else:
                                if rule == "RED001":
                                    cohort = "harmful_red001"
                                elif rule == "LOD003":
                                    cohort = "genuine_fp_lod003"
                                else:
                                    cohort = f"other_fp_{rule.lower()}"
                                label_source = f"{study_tag}_key:mismatch:{exp_rule}@{exp_line}"

                        s3_in, s3_qs, sid = _build_panel_s3_input(
                            lang, text, pdict, concepts, rule, line, quote, reason, edit
                        )
                        items.append(
                            {
                                "item_id": f"{study_tag}::{rid}::{sid}::{rule}",
                                "source": study_tag,
                                "doc_id": rid,
                                "persona": pdict["id"],
                                "sentence_id": sid,
                                "line": line,
                                "rule": rule,
                                "cohort": cohort,
                                "label_source": label_source,
                                "s3_input": s3_in,
                                "s3_questions": s3_qs,
                                "recorded_probs": None,
                            }
                        )
    return items


def make_variant_payload(
    s3_input: dict[str, Any], s3_questions: list[dict[str, Any]], variant: str
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any] | None]:
    """Return (main_body, main_questions, optional_edit_only_body) for A, B, or C."""
    inp = json.loads(json.dumps(s3_input))
    cf = inp["candidate_finding"]
    rule = cf["rule"]

    # Exclude non-gating LOD003 edit-fallback predicates (they never drop findings)
    gating_qs = [
        q
        for q in s3_questions
        if q["name"] not in ("edit_resolves_term", "edit_consistent_with_text")
    ]
    edit_only_body = None

    if variant == "A":
        qs = gating_qs
    elif variant == "B":
        inp["candidate_finding"] = {"rule": rule, "quote": cf["quote"]}
        qs = [q for q in gating_qs if q["name"] != "edit_logically_sound"]
        sound_qs = [q for q in gating_qs if q["name"] == "edit_logically_sound"]
        if sound_qs:
            edit_inp = json.loads(json.dumps(s3_input))
            edit_inp["candidate_finding"] = {"rule": rule, "quote": cf["quote"], "edit": cf["edit"]}
            edit_only_body = {
                "model": DECISIONS_MODEL,
                "input": json.dumps(edit_inp, ensure_ascii=False, sort_keys=True),
                "questions": sound_qs,
            }
    elif variant == "C":
        inp["candidate_finding"] = {"rule": rule}
        qs = [q for q in gating_qs if q["name"] != "edit_logically_sound"]
    else:
        raise ValueError(variant)

    body = {
        "model": DECISIONS_MODEL,
        "input": json.dumps(inp, ensure_ascii=False, sort_keys=True),
        "questions": qs,
    }
    return body, qs, edit_only_body


def evaluate_gate(
    rule: str, probs: dict[str, float | None], has_lookahead: bool, check_sound: bool
) -> bool:
    is_red1 = rule == "RED001"
    is_red2 = rule == "RED002"
    is_relevance = is_red1 or is_red2
    is_mis = rule == "MIS001"
    if is_red1:
        p_block = probs.get("adds_no_information")
        p_cov = probs.get("deletion_loses_nothing")
    elif is_red2:
        p_block = probs.get("off_goal")
        p_cov = 1.0
    elif is_mis:
        p_block = probs.get("genuine_blocker")
        p_cov = probs.get("not_already_addressed")
    else:
        p_block = probs.get("genuine_blocker")
        p_cov = probs.get("not_already_covered")
    p_res = (
        1.0 if (is_relevance or not has_lookahead) else probs.get("not_resolved_immediately", 1.0)
    )
    p_sound = probs.get("edit_logically_sound", 1.0) if (check_sound and rule == "LOD002") else 1.0

    blocker_floor = GATE_COVERED if (is_relevance or is_mis) else GATE_BLOCKER
    return bool(
        p_block is not None
        and p_block >= blocker_floor
        and p_cov is not None
        and p_cov >= GATE_COVERED
        and (is_relevance or not has_lookahead or (p_res is not None and p_res >= GATE_RESOLVED))
        and (
            not (check_sound and rule == "LOD002")
            or (p_sound is not None and p_sound >= GATE_SOUND)
        )
    )


def summarize_results(items: list[dict[str, Any]], runs: dict[str, Any]) -> dict[str, Any]:
    # Cohort definitions
    def bucket(it: dict[str, Any]) -> str:
        c = it["cohort"]
        if c == "harmful_red001":
            return "harmful_red001"
        if c == "genuine_fp_lod003":
            return "genuine_fp_lod003"
        if c.startswith("positive_"):
            return "all_positives"
        if c.startswith("other_fp_") or c.startswith("wrong_rule_"):
            return "other_fps"
        return "excluded_or_unlabeled"

    sub_buckets = {
        "harmful_red001": lambda it: it["cohort"] == "harmful_red001",
        "harmful_red001_reg385": lambda it: (
            it["doc_id"] == "reg385__ru-cal-lookup__control__target"
        ),
        "genuine_fp_lod003_all": lambda it: it["cohort"] == "genuine_fp_lod003",
        "genuine_fp_lod003_d9_390": lambda it: (
            it["cohort"] == "genuine_fp_lod003" and it["source"] == "d9"
        ),
        "genuine_fp_lod003_golden_390": lambda it: (
            it["cohort"] == "genuine_fp_lod003" and it["source"] == "golden"
        ),
        "genuine_fp_lod003_panel404": lambda it: (
            it["cohort"] == "genuine_fp_lod003" and it["source"] == "p404"
        ),
        "positive_red001": lambda it: it["cohort"] == "positive_red001",
        "positive_lod003": lambda it: it["cohort"] == "positive_lod003",
        "positive_other": lambda it: (
            it["cohort"].startswith("positive_")
            and it["cohort"] not in ("positive_red001", "positive_lod003")
        ),
        "all_positives": lambda it: it["cohort"].startswith("positive_"),
        "all_d9": lambda it: it["source"] == "d9",
        "all_golden": lambda it: it["source"] == "golden",
    }

    summary: dict[str, Any] = {"cohorts": {}, "predicates": {}}

    for bname, pred_fn in sub_buckets.items():
        subset = [it for it in items if pred_fn(it)]
        if not subset:
            continue
        bstats: dict[str, Any] = {"n_items": len(subset), "variants": {}}
        for var in ("A", "B", "C"):
            pass_flags = []
            for it in subset:
                iid = it["item_id"]
                has_la = bool(
                    it["s3_input"].get("immediate_next_sentences")
                    or it["s3_input"].get("code_after")
                )
                for rep in runs[var][iid]:
                    passed = evaluate_gate(
                        it["rule"],
                        rep["probs"],
                        has_la,
                        check_sound=(var in ("A", "B")),
                    )
                    pass_flags.append(1 if passed else 0)
            rate = sum(pass_flags) / len(pass_flags) if pass_flags else 0.0
            bstats["variants"][var] = {
                "passes": sum(pass_flags),
                "total": len(pass_flags),
                "pass_rate": round(rate, 4),
            }
        a_r = bstats["variants"]["A"]["pass_rate"]
        b_r = bstats["variants"]["B"]["pass_rate"]
        c_r = bstats["variants"]["C"]["pass_rate"]
        bstats["rel_delta_B_vs_A"] = round((b_r - a_r) / a_r, 4) if a_r > 0 else None
        bstats["rel_delta_C_vs_A"] = round((c_r - a_r) / a_r, 4) if a_r > 0 else None
        summary["cohorts"][bname] = bstats

    # Per-predicate probability distributions by (predicate, major_cohort, variant)
    pred_buckets: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for it in items:
        maj = bucket(it)
        if maj == "excluded_or_unlabeled":
            continue
        iid = it["item_id"]
        for var in ("A", "B", "C"):
            for rep in runs[var][iid]:
                for pname, val in rep["probs"].items():
                    if val is not None:
                        pred_buckets[(pname, maj, var)].append(float(val))

    for (pname, maj, var), vals in sorted(pred_buckets.items()):
        vals_sorted = sorted(vals)
        n = len(vals_sorted)
        p10 = vals_sorted[int(0.1 * (n - 1))] if n else 0.0
        p90 = vals_sorted[int(0.9 * (n - 1))] if n else 0.0
        thr = GATE_BLOCKER if pname == "genuine_blocker" else GATE_COVERED
        summary["predicates"].setdefault(pname, {}).setdefault(maj, {})[var] = {
            "n": n,
            "mean": round(statistics.mean(vals_sorted), 4),
            "median": round(statistics.median(vals_sorted), 4),
            "p10": round(p10, 4),
            "p90": round(p90, 4),
            "ge_050_rate": round(sum(v >= 0.50 for v in vals_sorted) / n, 4),
            "ge_thr_rate": round(sum(v >= thr for v in vals_sorted) / n, 4),
        }

    # Go/No-Go decision check
    harm = summary["cohorts"].get("harmful_red001", {})
    fp = summary["cohorts"].get("genuine_fp_lod003_all", {})
    pos = summary["cohorts"].get("all_positives", {})
    pos_red = summary["cohorts"].get("positive_red001", {})
    pos_lod = summary["cohorts"].get("positive_lod003", {})

    harm_red = -(harm.get("rel_delta_B_vs_A") or 0.0)
    fp_red = -(fp.get("rel_delta_B_vs_A") or 0.0)
    pos_keep = (
        pos["variants"]["B"]["pass_rate"] / pos["variants"]["A"]["pass_rate"]
        if pos and pos["variants"]["A"]["pass_rate"] > 0
        else 0.0
    )
    go = (harm_red >= 0.30 or fp_red >= 0.30) and pos_keep >= 0.90
    summary["decision"] = {
        "criterion": (
            "B lowers pass rate on harmful or genuine-FP by >=30% relative "
            "while keeping >=90% of positives"
        ),
        "harmful_red001_rel_reduction_B_vs_A": round(harm_red, 4),
        "genuine_fp_lod003_rel_reduction_B_vs_A": round(fp_red, 4),
        "all_positives_retention_B_vs_A": round(pos_keep, 4),
        "positive_red001_retention": round(
            pos_red["variants"]["B"]["pass_rate"] / pos_red["variants"]["A"]["pass_rate"], 4
        )
        if pos_red and pos_red["variants"]["A"]["pass_rate"] > 0
        else None,
        "positive_lod003_retention": round(
            pos_lod["variants"]["B"]["pass_rate"] / pos_lod["variants"]["A"]["pass_rate"], 4
        )
        if pos_lod and pos_lod["variants"]["A"]["pass_rate"] > 0
        else None,
        "verdict": "GO_TO_STEP_2" if go else "NO_GO",
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--k", type=int, default=2)
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args()

    golden_390, d9_390 = load_390_adjudication()
    items = collect_golden_items(golden_390) + collect_d9_items(d9_390) + collect_panel_items()

    print(f"Collected {len(items)} Stage 3 items:")
    print("  by source:", dict(Counter(it["source"] for it in items)))
    print("  by cohort:", dict(Counter(it["cohort"] for it in items)))
    print("  by rule:  ", dict(Counter(it["rule"] for it in items)))

    total_chars = 0
    total_calls = 0
    for it in items:
        for var in ("A", "B", "C"):
            body, _, edit_body = make_variant_payload(it["s3_input"], it["s3_questions"], var)
            total_chars += len(body["input"]) * args.k
            total_calls += args.k
            if edit_body is not None:
                total_chars += len(edit_body["input"]) * args.k
                total_calls += args.k
    est_tokens = total_chars / 3.5
    est_usd = (est_tokens / 1_000_000) * LUNA_RATES[0]
    print(
        f"Planned live calls: {total_calls}, est input tokens: {est_tokens:,.0f}, "
        f"est USD (uncached): ${est_usd:.4f}"
    )

    if args.dry_run:
        return

    client = openai.OpenAI(timeout=45.0, max_retries=2)
    lock = threading.Lock()
    usage_totals = {"input_tokens": 0, "cached_tokens": 0, "calls": 0, "errors": 0}

    def run_one(task: tuple[dict[str, Any], str, int]) -> tuple[str, str, int, dict[str, Any]]:
        it, var, rep_idx = task
        body, _qs, edit_body = make_variant_payload(it["s3_input"], it["s3_questions"], var)
        probs: dict[str, float | None] = {}
        t0 = time.monotonic()

        def _call(b: dict[str, Any]) -> None:
            resp = client.post("/decisions", cast_to=dict, body=b)
            u = resp.get("usage", {})
            det = u.get("input_tokens_details", {})
            with lock:
                usage_totals["input_tokens"] += int(u.get("input_tokens", 0) or 0)
                usage_totals["cached_tokens"] += int(det.get("cached_tokens", 0) or 0)
                usage_totals["calls"] += 1
            for q in b["questions"]:
                probs[q["name"]] = probability(resp, q["name"])

        try:
            _call(body)
            if edit_body is not None:
                _call(edit_body)
        except Exception as exc:
            with lock:
                usage_totals["errors"] += 1
            return (
                it["item_id"],
                var,
                rep_idx,
                {"probs": probs, "error": f"{type(exc).__name__}: {exc}"},
            )
        return (
            it["item_id"],
            var,
            rep_idx,
            {"probs": probs, "latency_s": round(time.monotonic() - t0, 3)},
        )

    tasks = [(it, var, rep) for it in items for var in ("A", "B", "C") for rep in range(args.k)]
    t_start = time.monotonic()
    runs: dict[str, dict[str, list[dict[str, Any]]]] = {
        var: {it["item_id"]: [None] * args.k for it in items} for var in ("A", "B", "C")
    }
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for iid, var, rep_idx, rec in pool.map(run_one, tasks):
            runs[var][iid][rep_idx] = rec
            done += 1
            if done % 200 == 0 or done == len(tasks):
                elapsed = time.monotonic() - t_start
                print(
                    f"  progress: {done}/{len(tasks)} ({elapsed:.1f}s, "
                    f"calls={usage_totals['calls']}, errors={usage_totals['errors']})",
                    flush=True,
                )

    uncached = max(0, usage_totals["input_tokens"] - usage_totals["cached_tokens"])
    total_usd = (
        uncached * LUNA_RATES[0] + usage_totals["cached_tokens"] * LUNA_RATES[1]
    ) / 1_000_000
    summary = summarize_results(items, runs)

    out = {
        "study": "stage3-without-argument",
        "issue": 410,
        "k": args.k,
        "elapsed_s": round(time.monotonic() - t_start, 2),
        "usage": {**usage_totals, "total_usd": round(total_usd, 6)},
        "summary": summary,
        "items": [
            {k: v for k, v in it.items() if k != "s3_input"}
            | {"quote": it["s3_input"]["candidate_finding"]["quote"]}
            for it in items
        ],
        "runs": runs,
    }
    out_path = HERE / "step1-results.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"\nDONE in {out['elapsed_s']}s | total_usd=${total_usd:.4f} "
        f"| errors={usage_totals['errors']}"
    )
    print(json.dumps(summary["decision"], indent=2))
    for k, v in summary["cohorts"].items():
        print(
            f"  {k:32s} (n={v['n_items']:3d}): "
            f"A={v['variants']['A']['pass_rate']:.3f}  "
            f"B={v['variants']['B']['pass_rate']:.3f} ({v['rel_delta_B_vs_A']})  "
            f"C={v['variants']['C']['pass_rate']:.3f} ({v['rel_delta_C_vs_A']})"
        )


if __name__ == "__main__":
    main()
