"""#424 Study: Re-run direct_astra_5rules at k=3 vs decide-v7 (#412 runs),
blind adjudication pack of all warnings, expert & clean-control restraint, and hindsight pack.

Live budget target: ~$3.00 (<= $4.00 cap):
  - Step 1: 3 fresh direct_astra_5rules runs on 12 D9 docs (~$1.95);
            3 decide-v7 D9 runs replayed offline from #412 archives ($0).
  - Step 2: Builds shuffled system-blinded warning adjudication packs for ALL run0 warnings
            from both systems (covering >=40/system + 100% of unique warnings).
  - Step 3: 12 D9 docs with per-doc expert personas + 8 reused #409/#411 clean controls
            on BOTH decide-v7 (~$0.35) and direct_astra_5rules (~$0.65).
  - Step 4: Builds system-blinded hindsight pack for exclusive marks between decide-v7 and Astra.
"""

from __future__ import annotations

import json
import os
import random
import statistics
import sys
import tarfile
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import openai
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS, measure  # noqa: E402

from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.reader_decider import (  # noqa: E402
    STAGE3_RED001_PREDICATES,
    _overlay_partitions,
)
from brainlint.sources import make_source, read_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402
from tests.quality_gate import LUNA_D9_ARCHIVE, REFERENCE  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

FIVE_RULES = {
    "MIS001": (
        "Sentence clashes with an active reader misconception without explicitly "
        "addressing or correcting it."
    ),
    "REF001": (
        "Back-reference (pronoun, demonstrative, citation) points to something "
        "never introduced earlier for this reader."
    ),
    "LOD003": (
        "Opaque specialized term, symbol, or domain concept unfamiliar to this reader "
        "(overlay 0 or 1) is used as known without inline or prior definition."
    ),
    "LOD002": (
        "Conclusion, causal claim, or instruction skips a necessary connecting premise "
        "or mechanism this reader cannot supply."
    ),
    "RED001": (
        "Pure empty filler or redundant repetition adding no concrete fact, value, "
        "step, condition, or source."
    ),
}
D9_RULES = {r: {"enabled": True} for r in FIVE_RULES}

# Exact #419 exclusive marks (5 decide-v7-only + 4 Astra-only)
PR419_DECIDE_ONLY = [
    "airlint-reviewer-en-terra#m2:LOD003@L87",
    "airlint-reviewer-ru-luna#m3:LOD003@L50",
    "brainlint-reviewer-ru-luna#m3:LOD003@L78",
    "brainlint-reviewer-ru-terra#m2:LOD002@L27",
    "brainlint-reviewer-ru-terra#m3:LOD003@L31",
]
PR419_ASTRA_ONLY = [
    "airlint-reviewer-ru-luna#m2:LOD003@L65",
    "airlint-reviewer-ru-luna#m5:LOD003@L98",
    "brainlint-reviewer-ru-terra#m1:LOD003@L25",
    "tutorial-event-loop-en-terra#m1:LOD003@L43",
]

# 8 verified clean controls reused verbatim from #409 and #411 (4 EN, 4 RU)
CLEAN_CONTROL_SPECS = [
    ("docs/research/stage2-per-rule/panel.json", "en-s2-sourdough", "v1", "novice"),
    ("docs/research/stage2-per-rule/panel.json", "ru-s2-ceramics", "v1", "novice"),
    ("docs/research/stage2-per-rule/panel.json", "ru-s2-optics", "v2", "novice"),
    ("docs/research/stage2-per-rule/panel.json", "en-s2-sailing", "v3", "expert"),
    ("docs/research/red001-dependency-predicate/panel.json", "en-dep-roofing", "v1", "target"),
    ("docs/research/red001-dependency-predicate/panel.json", "en-dep-allergy", "v1", "target"),
    ("docs/research/red001-dependency-predicate/panel.json", "ru-dep-greenhouse", "v1", "target"),
    (
        "docs/research/red001-dependency-predicate/panel.json",
        "ru-dep-boiler-pressure",
        "v1",
        "target",
    ),
]


def numbered_doc(text: str) -> str:
    return "\n".join(f"L{i}: {line}" for i, line in enumerate(text.splitlines(), 1))


def direct_schema(rule_ids: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["findings"],
        "properties": {
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["rule_id", "line", "quote", "reason", "edit"],
                    "properties": {
                        "rule_id": {"type": "string", "enum": rule_ids},
                        "line": {"type": "integer"},
                        "quote": {"type": "string"},
                        "reason": {"type": "string"},
                        "edit": {"type": "string"},
                    },
                },
            }
        },
    }


def make_system_prompt(rules: dict[str, str], lang: str) -> str:
    lang_name = "Russian" if lang == "ru" else "English"
    rule_lines = "\n".join(f"- {k}: {v}" for k, v in rules.items())
    return (
        "You are a precision-focused prose linter simulating ONE specific reader reading the "
        "document strictly from top to bottom.\n"
        "Report ONLY genuine comprehension blockers, dangling references, unaddressed "
        "misconceptions, or clear rule violations for THIS specific reader — never stylistic "
        "nitpicks or terms the reader already knows (`explicit_known`).\n"
        "Respect `explicit_unknown` (level 0) and `explicit_heard_of_only` (level 1: heard the "
        "name only, still needs explanation) and `active_misconceptions`.\n"
        "Do NOT flag a term if it is already explained earlier, in the same sentence, in the same "
        "table row, or in the immediately following 1–2 sentences. Do NOT repeat the same "
        "undefined term twice in the same section.\n"
        "For each finding, return:\n"
        "- `rule_id`: one of the allowed rule codes below\n"
        "- `line`: exact 1-based line number (matching `L<n>:`) of the first sentence where the "
        "reader hits the problem\n"
        "- `quote`: exact verbatim substring copied from that line\n"
        "- `reason` and `edit`: concise, concrete, written in "
        f"{lang_name}.\n\n"
        f"Allowed rules:\n{rule_lines}"
    )


def anchor_warning(source_text: str, finding: dict[str, Any]) -> dict[str, Any] | None:
    lines = source_text.splitlines(keepends=True)
    line_no = int(finding.get("line") or 0)
    if line_no < 1 or line_no > len(lines):
        return None
    line_start = sum(len(x) for x in lines[: line_no - 1])
    line_str = lines[line_no - 1]
    line_end = line_start + max(1, len(line_str.rstrip("\r\n")))
    quote = (finding.get("quote") or "").strip()
    start, end = line_start, min(len(source_text), line_end)
    if quote:
        pos = line_str.find(quote)
        if pos >= 0:
            start = line_start + pos
            end = start + len(quote)
    if end <= start:
        end = min(len(source_text), start + 1)
    return {
        "rule_id": finding["rule_id"],
        "line": line_no,
        "start": start,
        "end": end,
        "quote": quote,
        "message": f"“{quote}”: {finding.get('reason', '')} Edit: {finding.get('edit', '')}",
        "metrics": {"evidence": {"direct": [{"quote": quote}]}} if quote else {},
    }


def _offset_to_sid(source_text: str, start: int, end: int) -> str:
    _, sents = split_source(make_source("doc.md", source_text, "markdown"))
    for s in sents:
        if s.span[0] <= start < s.span[1] or (s.span[0] < end <= s.span[1]):
            return s.id
    # Fallback: closest sentence by start offset
    if sents:
        closest = min(sents, key=lambda s: abs(s.span[0] - start))
        return closest.id
    return "s0"


def _call_astra_one(
    client: openai.OpenAI,
    md_text: str,
    cfg: Any,
) -> dict[str, Any]:
    p_bundle = cfg.require_personas()
    persona = p_bundle.personas[0]
    known, familiar, unknown, _, _ = _overlay_partitions(persona, p_bundle.concepts)
    payload = {
        "reader": {
            "id": persona.id,
            "stereotype": persona.stereotype,
            "goal": persona.goal,
            "explicit_known": known,
            "explicit_heard_of_only": familiar,
            "explicit_unknown": unknown,
            "active_misconceptions": [
                {"id": m.id, "belief": m.text} for m in persona.misconceptions
            ],
        },
        "document": numbered_doc(md_text),
    }
    schema = direct_schema(list(FIVE_RULES.keys()))
    t0 = time.monotonic()
    resp = client.responses.create(
        model="gpt-6-astra",
        store=False,
        reasoning={"effort": "low"},
        max_output_tokens=4000,
        input=[
            {"role": "system", "content": make_system_prompt(FIVE_RULES, cfg.lang)},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "d9_direct_lint",
                "strict": True,
                "schema": schema,
            }
        },
    )
    lat = time.monotonic() - t0
    u = resp.usage
    in_t = int(getattr(u, "input_tokens", 0) or 0)
    det = getattr(u, "input_tokens_details", None)
    cached_t = int(getattr(det, "cached_tokens", 0) or 0)
    out_t = int(getattr(u, "output_tokens", 0) or 0)
    r_in, r_cache, r_out = RATES["gpt-6-astra"]
    usd = (max(0, in_t - cached_t) * r_in + cached_t * r_cache + out_t * r_out) / 1_000_000
    parsed = json.loads(resp.output_text or '{"findings":[]}')
    raw_findings = parsed.get("findings") or []
    ws = [w for f in raw_findings if (w := anchor_warning(md_text, f)) is not None]
    return {
        "raw_findings": raw_findings,
        "warnings": ws,
        "usd": round(usd, 6),
        "latency_s": round(lat, 3),
    }


def replay_decide_v7_run(d9_root: Path, archive_path: Path) -> dict[str, Any]:
    per_doc: dict[str, Any] = {}
    rule_exact: Counter[str] = Counter()
    rule_overlap: Counter[str] = Counter()
    rule_warnings: Counter[str] = Counter()
    hit_exact: set[str] = set()
    hit_overlap: set[str] = set()
    cells_sent: set[tuple[str, str, str, str]] = set()
    cells_line: set[tuple[str, int, str, str]] = set()
    all_warnings: list[dict[str, Any]] = []

    orig_answers = DecisionsBackend.answers
    legacy_red001_cache: dict[tuple[str, str], dict[str, Any]] = {}

    def _compat_answers(self: Any, body: dict[str, Any], names: list[str], desc: str) -> Any:
        try:
            return orig_answers(self, body, names, desc)
        except Exception:
            # Compatibility for pre-#425 #412 archives where RED001 Stage 3 combined both predicates
            if names == ["deletion_loses_nothing"]:
                legacy_q = [
                    {"type": "predicate", "name": k, "instructions": v}
                    for k, v in STAGE3_RED001_PREDICATES.items()
                ]
                legacy_body = {**body, "questions": legacy_q}
                both = orig_answers(self, legacy_body, list(STAGE3_RED001_PREDICATES), desc)
                inp = json.loads(body["input"])
                legacy_red001_cache[
                    (inp.get("sentence_id", ""), inp.get("reader", {}).get("id", ""))
                ] = both
                return {"deletion_loses_nothing": both["deletion_loses_nothing"]}
            if names == ["adds_no_information"]:
                inp = json.loads(body["input"])
                cached = legacy_red001_cache.get(
                    (inp.get("sentence_id", ""), inp.get("reader", {}).get("id", ""))
                )
                if cached is not None:
                    return {"adds_no_information": cached["adds_no_information"]}
            raise

    DecisionsBackend.answers = _compat_answers  # type: ignore[method-assign]
    try:
        with tempfile.TemporaryDirectory() as rec_tmp:
            with tarfile.open(archive_path) as tf:
                tf.extractall(rec_tmp, filter="data")
            for cfg_path in sorted((d9_root / "configs").glob("*.yaml")):
                doc_id = cfg_path.stem
                ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
                cfg = load_config(
                    str(cfg_path),
                    overrides={
                        "decider": "luna",
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(Path(rec_tmp) / f"{doc_id}.json"),
                        },
                        "rules": D9_RULES,
                    },
                )
                res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg)
                ws = [d.to_dict() for d in res.diagnostics]
                matched, _ = measure(ann, ws, [])
                pid = cfg.require_personas().personas[0].id

                for step in res.analysis.steps:
                    sid = step.sentence.id
                    for reader in step.personas:
                        for sig in reader.decision.signals:
                            cells_sent.add((doc_id, sid, reader.persona_id, sig.rule_id))

                for w in ws:
                    rule_warnings[w["rule_id"]] += 1
                    cells_line.add((doc_id, int(w["line"]), pid, w["rule_id"]))
                    ev = ((w.get("metrics") or {}).get("evidence") or {}).get("direct") or []
                    quote = ev[0].get("quote", "") if ev else ""
                    all_warnings.append(
                        {
                            "system": "decide_v7",
                            "doc_id": doc_id,
                            "lang": cfg.lang,
                            "rule_id": w["rule_id"],
                            "line": int(w["line"]),
                            "quote": quote,
                            "message": w["message"],
                        }
                    )

                for idx, mark in enumerate(ann["marks"], 1):
                    mr = mark["rule"]
                    mid = f"{doc_id}#m{idx}:{mr}@L{mark['line']}"
                    if idx in matched["rule_line"]:
                        rule_exact[mr] += 1
                        hit_exact.add(mid)
                    if idx in matched["overlap"]:
                        rule_overlap[mr] += 1
                        hit_overlap.add(mid)

                per_doc[doc_id] = {
                    "exact": len(matched["rule_line"]),
                    "overlaps": len(matched["overlap"]),
                    "warnings": len(ws),
                }
    finally:
        DecisionsBackend.answers = orig_answers  # type: ignore[method-assign]

    tot_w = sum(d["warnings"] for d in per_doc.values())
    tot_ov = sum(d["overlaps"] for d in per_doc.values())
    tot_ex = sum(d["exact"] for d in per_doc.values())
    return {
        "exact": tot_ex,
        "overlaps": tot_ov,
        "docs_hit": sum(1 for d in per_doc.values() if d["exact"] > 0 or d["overlaps"] > 0),
        "warnings": tot_w,
        "snr": round(tot_ov / tot_w, 4) if tot_w else 0.0,
        "per_rule_exact": dict(rule_exact),
        "per_rule_overlap": dict(rule_overlap),
        "per_rule_warnings": dict(rule_warnings),
        "hit_marks_exact": sorted(hit_exact),
        "hit_marks_overlap": sorted(hit_overlap),
        "per_doc": per_doc,
        "cells_sent": sorted(cells_sent),
        "cells_line": sorted(cells_line),
        "all_warnings": all_warnings,
    }


def run_astra_d9_once(client: openai.OpenAI, d9_root: Path) -> dict[str, Any]:
    doc_cfgs = sorted((d9_root / "configs").glob("*.yaml"))

    def _one(cfg_path: Path) -> tuple[str, dict[str, Any]]:
        doc_id = cfg_path.stem
        ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
        md_text = (CORPUS / f"{doc_id}.md").read_text(encoding="utf-8")
        cfg = load_config(str(cfg_path), overrides={"decider": "luna"})
        out = _call_astra_one(client, md_text, cfg)
        matched, _ = measure(ann, out["warnings"], [])
        pid = cfg.require_personas().personas[0].id
        return doc_id, {
            "ann": ann,
            "lang": cfg.lang,
            "pid": pid,
            "md_text": md_text,
            "matched": matched,
            **out,
        }

    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = dict(pool.map(_one, doc_cfgs))
    wall_s = time.monotonic() - t0

    per_doc: dict[str, Any] = {}
    rule_exact: Counter[str] = Counter()
    rule_overlap: Counter[str] = Counter()
    rule_warnings: Counter[str] = Counter()
    hit_exact: set[str] = set()
    hit_overlap: set[str] = set()
    cells_sent: set[tuple[str, str, str, str]] = set()
    cells_line: set[tuple[str, int, str, str]] = set()
    all_warnings: list[dict[str, Any]] = []
    tot_usd = 0.0

    for doc_id, rec in sorted(rows.items()):
        ann = rec["ann"]
        ws = rec["warnings"]
        matched = rec["matched"]
        pid = rec["pid"]
        tot_usd += rec["usd"]
        for w in ws:
            rule_warnings[w["rule_id"]] += 1
            sid = _offset_to_sid(rec["md_text"], w["start"], w["end"])
            cells_sent.add((doc_id, sid, pid, w["rule_id"]))
            cells_line.add((doc_id, int(w["line"]), pid, w["rule_id"]))
            all_warnings.append(
                {
                    "system": "direct_astra_5rules",
                    "doc_id": doc_id,
                    "lang": rec["lang"],
                    "rule_id": w["rule_id"],
                    "line": int(w["line"]),
                    "quote": w.get("quote", ""),
                    "message": w["message"],
                }
            )
        for idx, mark in enumerate(ann["marks"], 1):
            mr = mark["rule"]
            mid = f"{doc_id}#m{idx}:{mr}@L{mark['line']}"
            if idx in matched["rule_line"]:
                rule_exact[mr] += 1
                hit_exact.add(mid)
            if idx in matched["overlap"]:
                rule_overlap[mr] += 1
                hit_overlap.add(mid)
        per_doc[doc_id] = {
            "exact": len(matched["rule_line"]),
            "overlaps": len(matched["overlap"]),
            "warnings": len(ws),
            "usd": rec["usd"],
            "latency_s": rec["latency_s"],
        }

    tot_w = sum(d["warnings"] for d in per_doc.values())
    tot_ov = sum(d["overlaps"] for d in per_doc.values())
    tot_ex = sum(d["exact"] for d in per_doc.values())
    return {
        "exact": tot_ex,
        "overlaps": tot_ov,
        "docs_hit": sum(1 for d in per_doc.values() if d["exact"] > 0 or d["overlaps"] > 0),
        "warnings": tot_w,
        "snr": round(tot_ov / tot_w, 4) if tot_w else 0.0,
        "per_rule_exact": dict(rule_exact),
        "per_rule_overlap": dict(rule_overlap),
        "per_rule_warnings": dict(rule_warnings),
        "hit_marks_exact": sorted(hit_exact),
        "hit_marks_overlap": sorted(hit_overlap),
        "per_doc": per_doc,
        "cells_sent": sorted(cells_sent),
        "cells_line": sorted(cells_line),
        "all_warnings": all_warnings,
        "usd_total": round(tot_usd, 6),
        "wall_s": round(wall_s, 2),
    }


def flip_metrics(runs: list[dict[str, Any]], key: str) -> dict[str, Any]:
    sets = [set(tuple(x) for x in r[key]) for r in runs]
    union = set().union(*sets)
    if not union:
        return {"ever_fired": 0, "flips": 0, "repro_3of3": 0, "flip_rate": 0.0, "repro_rate": 1.0}
    repro = sum(1 for c in union if all(c in s for s in sets))
    flips = len(union) - repro
    return {
        "ever_fired": len(union),
        "flips": flips,
        "repro_3of3": repro,
        "flip_rate": round(flips / len(union), 4),
        "repro_rate": round(repro / len(union), 4),
    }


def _context_excerpt(md_text: str, line_no: int) -> dict[str, Any]:
    lines = md_text.splitlines()
    lo = max(1, line_no - 18)
    hi = min(len(lines), line_no + 2)
    before = [f"L{i}: {lines[i - 1]}" for i in range(lo, line_no)]
    flagged = f"L{line_no}: {lines[line_no - 1]}" if 1 <= line_no <= len(lines) else ""
    lookahead = [f"L{i}: {lines[i - 1]}" for i in range(line_no + 1, hi + 1)]
    return {
        "context_before": "\n".join(before),
        "flagged_line": flagged,
        "lookahead_2_lines": "\n".join(lookahead),
    }


def _build_expert_cfg(orig_cfg_path: Path, expert_spec: dict[str, Any], backend: str) -> Any:
    raw = yaml.safe_load(orig_cfg_path.read_text(encoding="utf-8"))
    orig_p = raw["personas"][0]
    raw_concepts = expert_spec["concepts"]
    concepts = {
        k: {
            "label": (v.get("label") if isinstance(v, dict) else None) or k.replace("_", " "),
            **(v if isinstance(v, dict) else {}),
        }
        for k, v in (
            raw_concepts.items()
            if isinstance(raw_concepts, dict)
            else [(c, {}) for c in raw_concepts]
        )
    }
    overlay = {c: 3 for c in concepts}
    expert_persona = {
        "id": f"{orig_p['id']}-expert",
        "audience": "primary",
        "stereotype": expert_spec["stereotype"],
        "goal": orig_p["goal"],
        "load_ceiling": 3,
        "informativeness_floor": 0,
        "overlay": overlay,
        "misconceptions": [],
    }
    lang = "ru" if "-ru-" in orig_cfg_path.stem else "en"
    return load_config(
        overrides={
            "lang": lang,
            "decider": "luna",
            "llm": {"backend": backend},
            "rules": D9_RULES,
            "concepts": concepts,
            "personas": [expert_persona],
        }
    )


def _load_clean_controls() -> list[dict[str, Any]]:
    controls: list[dict[str, Any]] = []
    for rel_path, topic_id, variant_id, persona_id in CLEAN_CONTROL_SPECS:
        data = json.loads((ROOT / rel_path).read_text(encoding="utf-8"))
        topic = next(t for t in data["topics"] if t["id"] == topic_id)
        persona = dict(next(p for p in topic["personas"] if p["id"] == persona_id))
        persona.setdefault("audience", "primary")
        persona.setdefault("load_ceiling", 3)
        persona.setdefault("informativeness_floor", 0)
        text = topic["variants"][variant_id]
        controls.append(
            {
                "id": f"{topic_id}__{variant_id}__{persona_id}",
                "source_study": rel_path,
                "lang": topic["lang"],
                "concepts": topic.get("concepts") or {},
                "persona": persona,
                "text": text,
            }
        )
    return controls


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        env_path = ROOT / ".env"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("OPENAI_API_KEY="):
                    os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip().strip("\"'")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is required")

    client = openai.OpenAI(timeout=90.0, max_retries=2)
    expert_specs = json.loads((HERE / "expert_personas.json").read_text(encoding="utf-8"))[
        "personas"
    ]
    total_live_usd = 0.0

    with tempfile.TemporaryDirectory() as td:
        d9_root = Path(td)
        with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
            tf.extractall(d9_root, filter="data")
        doc_cfgs = sorted((d9_root / "configs").glob("*.yaml"))

        # ---- STEP 1: k=3 decide-v7 (#412 offline replay) vs k=3 direct_astra_5rules (live) ----
        print(
            "=== STEP 1: k=3 decide-v7 (offline #412) vs direct_astra_5rules (live) ===", flush=True
        )
        d7_archives = [
            LUNA_D9_ARCHIVE,
            ROOT / "docs/research/recording-noise/run1-d9.tar.gz",
            ROOT / "docs/research/recording-noise/run2-d9.tar.gz",
        ]
        decide_runs = [replay_decide_v7_run(d9_root, arch) for arch in d7_archives]
        for i, r in enumerate(decide_runs):
            print(
                f"  decide_v7 run{i}: exact={r['exact']}/32 ov={r['overlaps']}/34 "
                f"docs={r['docs_hit']}/12 w={r['warnings']} snr={r['snr']:.3f}",
                flush=True,
            )

        astra_runs = []
        for i in range(3):
            r = run_astra_d9_once(client, d9_root)
            astra_runs.append(r)
            total_live_usd += r["usd_total"]
            print(
                f"  direct_astra_5rules run{i}: exact={r['exact']}/32 ov={r['overlaps']}/34 "
                f"docs={r['docs_hit']}/12 w={r['warnings']} snr={r['snr']:.3f} "
                f"usd=${r['usd_total']:.4f} wall={r['wall_s']}s",
                flush=True,
            )

        def _summarize_k3(runs: list[dict[str, Any]]) -> dict[str, Any]:
            out: dict[str, Any] = {}
            for k in ("exact", "overlaps", "docs_hit", "warnings", "snr"):
                vals = [r[k] for r in runs]
                out[k] = {
                    "values": vals,
                    "mean": round(statistics.mean(vals), 2),
                    "min": min(vals),
                    "max": max(vals),
                }
            out["flip_sentence_cell"] = flip_metrics(runs, "cells_sent")
            out["flip_line_cell"] = flip_metrics(runs, "cells_line")
            return out

        step1 = {
            "decide_v7_summary": _summarize_k3(decide_runs),
            "direct_astra_5rules_summary": _summarize_k3(astra_runs),
            "decide_v7_runs": decide_runs,
            "direct_astra_5rules_runs": astra_runs,
        }
        print(
            "  Flip rates (sentence cell): "
            f"decide_v7={step1['decide_v7_summary']['flip_sentence_cell']} | "
            f"astra={step1['direct_astra_5rules_summary']['flip_sentence_cell']}",
            flush=True,
        )

        # ---- STEP 2: Build shuffled system-blinded adjudication pack for ALL run0 warnings ----
        print("=== STEP 2: Building blinded adjudication packs (ALL run0 warnings) ===", flush=True)
        personas_by_doc: dict[str, dict[str, Any]] = {}
        md_by_doc: dict[str, str] = {}
        for cfg_path in doc_cfgs:
            doc_id = cfg_path.stem
            cfg = load_config(str(cfg_path), overrides={"decider": "luna"})
            p = cfg.require_personas().personas[0]
            personas_by_doc[doc_id] = {
                "id": p.id,
                "stereotype": p.stereotype,
                "goal": p.goal,
                "misconceptions": [m.text for m in p.misconceptions],
            }
            md_by_doc[doc_id] = (CORPUS / f"{doc_id}.md").read_text(encoding="utf-8")

        d7_w0 = decide_runs[0]["all_warnings"]
        as_w0 = astra_runs[0]["all_warnings"]

        def _is_matched_other(w: dict[str, Any], others: list[dict[str, Any]]) -> bool:
            return any(
                o["doc_id"] == w["doc_id"]
                and o["rule_id"] == w["rule_id"]
                and abs(o["line"] - w["line"]) <= 1
                for o in others
            )

        combined_w: list[dict[str, Any]] = []
        for w in d7_w0:
            combined_w.append({**w, "shared_with_other": _is_matched_other(w, as_w0)})
        for w in as_w0:
            combined_w.append({**w, "shared_with_other": _is_matched_other(w, d7_w0)})

        rng = random.Random(4242026)
        rng.shuffle(combined_w)

        blind_rows: list[dict[str, Any]] = []
        unblind_map: dict[str, dict[str, Any]] = {}
        for idx, w in enumerate(combined_w, 1):
            rid = f"W{idx:03d}"
            unblind_map[rid] = {
                "system": w["system"],
                "doc_id": w["doc_id"],
                "rule_id": w["rule_id"],
                "line": w["line"],
                "shared_with_other": w["shared_with_other"],
            }
            exc = _context_excerpt(md_by_doc[w["doc_id"]], w["line"])
            blind_rows.append(
                {
                    "row_id": rid,
                    "doc_id": w["doc_id"],
                    "lang": w["lang"],
                    "reader": personas_by_doc[w["doc_id"]],
                    "rule_id": w["rule_id"],
                    "line": w["line"],
                    "quote": w["quote"],
                    "warning_text": w["message"],
                    **exc,
                }
            )

        mid = len(blind_rows) // 2
        (HERE / "blind-warnings-batch1.json").write_text(
            json.dumps({"rows": blind_rows[:mid]}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (HERE / "blind-warnings-batch2.json").write_text(
            json.dumps({"rows": blind_rows[mid:]}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (HERE / "blind-warnings-unblind.json").write_text(
            json.dumps(unblind_map, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(
            f"  Pack built: {len(d7_w0)} decide_v7 + {len(as_w0)} astra = {len(blind_rows)} rows "
            f"(batch1={mid}, batch2={len(blind_rows) - mid})",
            flush=True,
        )

        # ---- STEP 3: Expert D9 (12 docs) + 8 Reused Clean Controls on BOTH systems ----
        print("=== STEP 3: Expert D9 (12 docs) & 8 Clean Controls (BOTH systems) ===", flush=True)
        expert_decide: dict[str, Any] = {}
        expert_astra: dict[str, Any] = {}
        exp_d7_usd = 0.0
        exp_as_usd = 0.0

        with tempfile.TemporaryDirectory() as cache_tmp:
            prev_cache = os.environ.get("BRAINLINT_CACHE")
            os.environ["BRAINLINT_CACHE"] = cache_tmp
            try:

                def _exp_d7_one(cfg_path: Path) -> tuple[str, dict[str, Any]]:
                    doc_id = cfg_path.stem
                    cfg = _build_expert_cfg(cfg_path, expert_specs[doc_id], "openai")
                    ext, dec = build_backends(cfg, need_extraction=False)
                    t0 = time.monotonic()
                    res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg, ext, dec)
                    lat = time.monotonic() - t0
                    ws = [d.to_dict() for d in res.diagnostics]
                    usd = float((res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0)
                    return doc_id, {
                        "warnings": len(ws),
                        "by_rule": dict(Counter(w["rule_id"] for w in ws)),
                        "usd": round(usd, 6),
                        "latency_s": round(lat, 2),
                        "items": [
                            {"rule_id": w["rule_id"], "line": w["line"], "message": w["message"]}
                            for w in ws
                        ],
                    }

                with ThreadPoolExecutor(max_workers=4) as pool:
                    expert_decide = dict(pool.map(_exp_d7_one, doc_cfgs))

                def _exp_as_one(cfg_path: Path) -> tuple[str, dict[str, Any]]:
                    doc_id = cfg_path.stem
                    cfg = _build_expert_cfg(cfg_path, expert_specs[doc_id], "openai")
                    md_text = (CORPUS / f"{doc_id}.md").read_text(encoding="utf-8")
                    out = _call_astra_one(client, md_text, cfg)
                    ws = out["warnings"]
                    return doc_id, {
                        "warnings": len(ws),
                        "by_rule": dict(Counter(w["rule_id"] for w in ws)),
                        "usd": out["usd"],
                        "latency_s": out["latency_s"],
                        "items": [
                            {"rule_id": w["rule_id"], "line": w["line"], "message": w["message"]}
                            for w in ws
                        ],
                    }

                with ThreadPoolExecutor(max_workers=4) as pool:
                    expert_astra = dict(pool.map(_exp_as_one, doc_cfgs))

                exp_d7_usd = sum(v["usd"] for v in expert_decide.values())
                exp_as_usd = sum(v["usd"] for v in expert_astra.values())
                total_live_usd += exp_d7_usd + exp_as_usd
                print(
                    f"  Expert D9: decide_v7={sum(v['warnings'] for v in expert_decide.values())} "
                    f"warnings (${exp_d7_usd:.4f}) | "
                    f"astra={sum(v['warnings'] for v in expert_astra.values())} "
                    f"warnings (${exp_as_usd:.4f})",
                    flush=True,
                )

                # 8 Clean controls from #409 and #411
                controls = _load_clean_controls()
                ctrl_decide: dict[str, Any] = {}
                ctrl_astra: dict[str, Any] = {}
                for c in controls:
                    cfg = load_config(
                        overrides={
                            "lang": c["lang"],
                            "decider": "luna",
                            "llm": {"backend": "openai"},
                            "rules": D9_RULES,
                            "concepts": c["concepts"],
                            "personas": [c["persona"]],
                        }
                    )
                    ext, dec = build_backends(cfg, need_extraction=False)
                    res = lint(make_source(f"{c['id']}.md", c["text"], "markdown"), cfg, ext, dec)
                    ws_d7 = [d.to_dict() for d in res.diagnostics]
                    u_d7 = float((res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0)
                    ctrl_decide[c["id"]] = {
                        "warnings": len(ws_d7),
                        "by_rule": dict(Counter(w["rule_id"] for w in ws_d7)),
                        "usd": round(u_d7, 6),
                        "items": [
                            {"rule_id": w["rule_id"], "line": w["line"], "message": w["message"]}
                            for w in ws_d7
                        ],
                    }
                    out_as = _call_astra_one(client, c["text"], cfg)
                    ws_as = out_as["warnings"]
                    ctrl_astra[c["id"]] = {
                        "warnings": len(ws_as),
                        "by_rule": dict(Counter(w["rule_id"] for w in ws_as)),
                        "usd": out_as["usd"],
                        "items": [
                            {"rule_id": w["rule_id"], "line": w["line"], "message": w["message"]}
                            for w in ws_as
                        ],
                    }
                    total_live_usd += u_d7 + out_as["usd"]

                print(
                    f"  Clean controls (8): "
                    f"decide_v7={sum(v['warnings'] for v in ctrl_decide.values())} warnings "
                    f"({sum(v['warnings'] == 0 for v in ctrl_decide.values())}/8 silent) | "
                    f"astra={sum(v['warnings'] for v in ctrl_astra.values())} warnings "
                    f"({sum(v['warnings'] == 0 for v in ctrl_astra.values())}/8 silent)",
                    flush=True,
                )
            finally:
                if prev_cache is None:
                    os.environ.pop("BRAINLINT_CACHE", None)
                else:
                    os.environ["BRAINLINT_CACHE"] = prev_cache

        # ---- STEP 4: Build blinded hindsight pack for exclusive marks ----
        print("=== STEP 4: Building blinded hindsight pack ===", flush=True)
        d7_mark_counts: Counter[str] = Counter()
        for r in decide_runs:
            for m in r["hit_marks_overlap"]:
                d7_mark_counts[m] += 1
        as_mark_counts: Counter[str] = Counter()
        for r in astra_runs:
            for m in r["hit_marks_overlap"]:
                as_mark_counts[m] += 1

        # Include all 9 #419 exclusive marks + any k=3 exclusive marks (>=2/3 vs 0/3)
        exclusive_ids: dict[str, str] = {}
        for m in PR419_DECIDE_ONLY:
            exclusive_ids[m] = "pr419_decide_v7_only"
        for m in PR419_ASTRA_ONLY:
            exclusive_ids[m] = "pr419_astra_only"
        for m, c in d7_mark_counts.items():
            if c >= 2 and as_mark_counts.get(m, 0) == 0 and m not in exclusive_ids:
                exclusive_ids[m] = "k3_decide_v7_only"
        for m, c in as_mark_counts.items():
            if c >= 2 and d7_mark_counts.get(m, 0) == 0 and m not in exclusive_ids:
                exclusive_ids[m] = "k3_astra_only"

        hindsight_items: list[dict[str, Any]] = []
        hindsight_unblind: dict[str, dict[str, Any]] = {}
        sorted_mids = sorted(exclusive_ids.keys())
        rng.shuffle(sorted_mids)
        for idx, mid_str in enumerate(sorted_mids, 1):
            hid = f"H{idx:02d}"
            # Parse "<doc_id>#m<num>:<rule>@L<line>"
            doc_id, rest = mid_str.split("#m", 1)
            m_num_s, rest2 = rest.split(":", 1)
            rule_s, line_s = rest2.split("@L", 1)
            m_num = int(m_num_s)
            ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
            mark_obj = ann["marks"][m_num - 1]
            hindsight_unblind[hid] = {
                "mark_id": mid_str,
                "group": exclusive_ids[mid_str],
                "decide_v7_k3_hits": d7_mark_counts.get(mid_str, 0),
                "astra_k3_hits": as_mark_counts.get(mid_str, 0),
            }
            hindsight_items.append(
                {
                    "id": hid,
                    "doc_id": doc_id,
                    "rule": rule_s,
                    "mark_line": int(line_s),
                    "mark_note": mark_obj.get("note") or mark_obj.get("quote") or str(mark_obj),
                    "reader": personas_by_doc[doc_id],
                    "full_numbered_document": numbered_doc(md_by_doc[doc_id]),
                }
            )

        (HERE / "hindsight-pack.json").write_text(
            json.dumps({"items": hindsight_items}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (HERE / "hindsight-unblind.json").write_text(
            json.dumps(hindsight_unblind, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # Save complete raw results
        results = {
            "study": "issue-424-d9-direct-vs-iterative",
            "total_live_usd": round(total_live_usd, 6),
            "step1_k3": step1,
            "step3_restraint": {
                "expert_d9": {
                    "decide_v7": {
                        "total_warnings": sum(v["warnings"] for v in expert_decide.values()),
                        "silent_docs": sum(v["warnings"] == 0 for v in expert_decide.values()),
                        "by_rule": dict(
                            sum((Counter(v["by_rule"]) for v in expert_decide.values()), Counter())
                        ),
                        "usd_total": round(exp_d7_usd, 6),
                        "per_doc": expert_decide,
                    },
                    "direct_astra_5rules": {
                        "total_warnings": sum(v["warnings"] for v in expert_astra.values()),
                        "silent_docs": sum(v["warnings"] == 0 for v in expert_astra.values()),
                        "by_rule": dict(
                            sum((Counter(v["by_rule"]) for v in expert_astra.values()), Counter())
                        ),
                        "usd_total": round(exp_as_usd, 6),
                        "per_doc": expert_astra,
                    },
                },
                "clean_controls_8": {
                    "decide_v7": {
                        "total_warnings": sum(v["warnings"] for v in ctrl_decide.values()),
                        "silent_cases": sum(v["warnings"] == 0 for v in ctrl_decide.values()),
                        "by_rule": dict(
                            sum((Counter(v["by_rule"]) for v in ctrl_decide.values()), Counter())
                        ),
                        "usd_total": round(sum(v["usd"] for v in ctrl_decide.values()), 6),
                        "per_case": ctrl_decide,
                    },
                    "direct_astra_5rules": {
                        "total_warnings": sum(v["warnings"] for v in ctrl_astra.values()),
                        "silent_cases": sum(v["warnings"] == 0 for v in ctrl_astra.values()),
                        "by_rule": dict(
                            sum((Counter(v["by_rule"]) for v in ctrl_astra.values()), Counter())
                        ),
                        "usd_total": round(sum(v["usd"] for v in ctrl_astra.values()), 6),
                        "per_case": ctrl_astra,
                    },
                },
            },
            "step4_hindsight_counts": {
                "n_items": len(hindsight_items),
                "decide_v7_mark_hits": dict(d7_mark_counts),
                "astra_mark_hits": dict(as_mark_counts),
            },
        }
        (HERE / "results.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"DONE! Total live spend: ${total_live_usd:.4f}", flush=True)


if __name__ == "__main__":
    main()
