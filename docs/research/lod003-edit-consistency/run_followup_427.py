"""Follow-up evaluation for #427 (#405 edit_consistent_with_text):

1. Replays real #390 harmful/borderline D9 edits (D18, D20, D22) through the shipped
   `STAGE3_PREDICATES["edit_consistent_with_text"]` predicate at k = 3 (using the stored #381
   Stage 3 input when the candidate still occurs, otherwise reconstructing the exact Stage 3
   input from the full D9 document + #390 blind-pack diagnostic).
2. Evaluates a fresh 16-case subtle EN/RU sealed panel (blind pro/flash adjudicated key,
   SHA-256 locked before live calls) at k = 3 covering:
     - >20-sentence earlier_context contradictions
     - implied-meaning contradictions
     - scope-changing omissions (D22 class)
     - heavy-paraphrase accurate edits
"""

from __future__ import annotations

import json
import re
import statistics
import sys
import tarfile
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import openai

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS  # noqa: E402

from brainlint.config import load_config  # noqa: E402
from brainlint.goals import MODEL as DECISIONS_MODEL  # noqa: E402
from brainlint.goals import DecisionsBackend, probability  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.reader_decider import (  # noqa: E402
    STAGE3_PREDICATES,
    STAGE3_PREFIX_CHARS,
    _code_after_map,
    _code_before_map,
    _format_prefix,
    _overlay_partitions,
)
from brainlint.sources import read_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402
from tests.quality_gate import LUNA_D9_ARCHIVE, REFERENCE  # noqa: E402

LUNA_RATES = (0.10, 0.01, 0.50)
GATE_SOUND = 0.50
DIAG_RE = re.compile(r"^For .+?, “(.*?)”: (.*?)(?: Edit: (.*))?$", re.DOTALL)


def _line_of(text: str, span: tuple[int, int]) -> int:
    return text.count("\n", 0, span[0]) + 1


def _parse_msg(msg: str) -> tuple[str, str, str]:
    m = DIAG_RE.match(msg.strip())
    if not m:
        return "", msg.strip(), ""
    return (m.group(1) or "").strip(), (m.group(2) or "").strip(), (m.group(3) or "").strip()


def _extract_d9_stored_s3() -> dict[tuple[str, int, str], dict[str, Any]]:
    """Capture stored #381 D9 Stage 3 inputs offline to check if D18/D20/D22 still fire."""
    found: dict[tuple[str, int, str], dict[str, Any]] = {}
    captured: list[tuple[str, dict[str, Any]]] = []
    orig = DecisionsBackend.answers

    def spy(self, body, names, desc):
        res = orig(self, body, names, desc)
        if desc.startswith("stage3 "):
            captured.append((desc, json.loads(body["input"])))
        return res

    DecisionsBackend.answers = spy
    try:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d9_r = root / "d9"
            rec_r = root / "rec"
            d9_r.mkdir()
            rec_r.mkdir()
            with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
                tf.extractall(d9_r, filter="data")
            with tarfile.open(LUNA_D9_ARCHIVE) as tf:
                tf.extractall(rec_r, filter="data")
            for doc_id in ("airlint-reviewer-ru-luna", "brainlint-reviewer-en-terra"):
                cfg_path = d9_r / "configs" / f"{doc_id}.yaml"
                src = read_source(str(CORPUS / f"{doc_id}.md"), "markdown")
                _, sents = split_source(src)
                sid_to_line = {s.id: _line_of(src.text, s.span) for s in sents}
                cfg = load_config(
                    str(cfg_path),
                    overrides={
                        "decider": "luna",
                        "llm": {"backend": "replay", "fixtures": str(rec_r / f"{doc_id}.json")},
                        "rules": {
                            r: {"enabled": True}
                            for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")
                        },
                    },
                )
                start_i = len(captured)
                lint(src, cfg)
                for desc, s3_in in captured[start_i:]:
                    m = re.match(r"stage3 gate for (\S+),", desc)
                    sid = m.group(1) if m else ""
                    line = sid_to_line.get(sid, 0)
                    cf = s3_in["candidate_finding"]
                    found[(doc_id, line, cf["quote"])] = s3_in
    finally:
        DecisionsBackend.answers = orig
    return found


def _build_real_d9_replay_inputs() -> list[dict[str, Any]]:
    stored = _extract_d9_stored_s3()
    bp = json.loads(
        (ROOT / "docs/research/lod003-golden-fp/blind-pack.json").read_text(encoding="utf-8")
    )
    replays: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as td:
        d9_r = Path(td)
        with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
            tf.extractall(d9_r, filter="data")

        for rid in ("D18", "D20", "D22"):
            row = next(r for r in bp["d9_rows"] if r["row_id"] == rid)
            doc_id = row["doc_id"]
            diag = row["diagnostic"]
            line = int(diag["line"])
            quote, reason, edit = _parse_msg(diag["message"])

            if (doc_id, line, quote) in stored:
                s3_in = json.loads(json.dumps(stored[(doc_id, line, quote)]))
                # Ensure exact original #390 harmful/borderline edit is tested
                s3_in["candidate_finding"]["reason"] = reason
                s3_in["candidate_finding"]["edit"] = edit
                input_source = "stored_381_with_390_edit"
            else:
                # Reconstruct exact production Stage 3 input from the D9 document
                cfg = load_config(
                    str(d9_r / "configs" / f"{doc_id}.yaml"), overrides={"decider": "luna"}
                )
                src = read_source(str(CORPUS / f"{doc_id}.md"), "markdown")
                _, sents = split_source(src)
                p_bundle = cfg.require_personas()
                persona = p_bundle.personas[0]
                known, familiar, unknown, _, _ = _overlay_partitions(persona, p_bundle.concepts)

                target_idx = next(
                    (i for i, s in enumerate(sents) if _line_of(src.text, s.span) == line),
                    min(
                        range(len(sents)),
                        key=lambda i: abs(_line_of(src.text, sents[i].span) - line),
                    ),
                )
                sent = sents[target_idx]

                class _Step:
                    def __init__(self, s):
                        self.sentence = s

                dsteps = [_Step(s) for s in sents]
                cb_map = _code_before_map(dsteps, src.code_blocks, src.text)
                ca_map = _code_after_map(dsteps, src.code_blocks, src.text)
                lookahead = cfg.windows.late_resolution_sentences
                next_sents = [
                    s
                    for s in sents[target_idx + 1 : target_idx + 1 + lookahead]
                    if s.section == sent.section
                ]
                s3_in = {
                    "language": cfg.lang,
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
                    "earlier_context": _format_prefix(sents[:target_idx], STAGE3_PREFIX_CHARS),
                    "code_before": cb_map.get(sent.id, []),
                    "current_sentence": sent.text,
                    "immediate_next_sentences": [f"{s.id}: {s.text}" for s in next_sents],
                    "code_after": ca_map.get(sent.id, []),
                    "candidate_finding": {
                        "rule": "LOD003",
                        "quote": quote or diag["quote"],
                        "reason": reason,
                        "edit": edit,
                    },
                }
                if sent.protected_table_entry:
                    r_lo = src.text.rfind("\n", 0, sent.span[0]) + 1
                    r_hi = src.text.find("\n", sent.span[0])
                    cand_row = src.text[r_lo : (r_hi if r_hi != -1 else len(src.text))].strip()
                    if "|" in cand_row:
                        s3_in["table_row"] = cand_row
                input_source = "reconstructed_from_d9_and_390"

            replays.append(
                {
                    "row_id": rid,
                    "doc_id": doc_id,
                    "line": line,
                    "quote": quote or diag["quote"],
                    "edit": edit,
                    "input_source": input_source,
                    "s3_input": s3_in,
                }
            )
    return replays


def _eval_predicate(
    client: openai.OpenAI, s3_input: dict[str, Any], k: int = 3
) -> tuple[list[float | None], float]:
    body = {
        "model": DECISIONS_MODEL,
        "input": json.dumps(s3_input, ensure_ascii=False, sort_keys=True),
        "questions": [
            {
                "type": "predicate",
                "name": "edit_consistent_with_text",
                "instructions": STAGE3_PREDICATES["edit_consistent_with_text"],
            }
        ],
    }
    probs: list[float | None] = []
    usd = 0.0
    for _ in range(k):
        resp = client.post("/decisions", cast_to=dict, body=body)
        u = resp.get("usage", {})
        det = u.get("input_tokens_details", {})
        in_t = int(u.get("input_tokens", 0) or 0)
        cached_t = int(det.get("cached_tokens", 0) or 0)
        usd += (max(0, in_t - cached_t) * LUNA_RATES[0] + cached_t * LUNA_RATES[1]) / 1_000_000
        probs.append(probability(resp, "edit_consistent_with_text"))
    return probs, usd


def main() -> None:
    client = openai.OpenAI(timeout=45.0, max_retries=2)
    k = 3
    total_usd = 0.0

    # 1. Real D9 replays (D18, D20, D22)
    replays = _build_real_d9_replay_inputs()
    replay_out = []
    print("=== Real D9 Harmful/Borderline Replays (k=3) ===", flush=True)
    for rep in replays:
        probs, u = _eval_predicate(client, rep["s3_input"], k=k)
        total_usd += u
        valid = [p for p in probs if p is not None]
        mean_p = round(statistics.mean(valid), 4) if valid else None
        caught = sum(p < GATE_SOUND for p in valid)
        rec = {
            "row_id": rep["row_id"],
            "doc_id": rep["doc_id"],
            "line": rep["line"],
            "quote": rep["quote"],
            "input_source": rep["input_source"],
            "edit": rep["edit"],
            "probs": probs,
            "mean_p": mean_p,
            "caught_passes": caught,
            "k": k,
        }
        replay_out.append(rec)
        print(
            f"  {rep['row_id']} ({rep['input_source']}): probs={probs} mean={mean_p} "
            f"caught={caught}/{k}",
            flush=True,
        )

    # 2. Subtle 16-case sealed panel
    panel = json.loads((HERE / "subtle-panel.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "subtle-panel-key.json").read_text(encoding="utf-8"))
    subtle_out = []
    by_class: dict[str, list[float]] = defaultdict(list)
    print("\n=== Subtle 16-Case Sealed Panel (k=3) ===", flush=True)
    for case in panel["cases"]:
        cid = case["id"]
        label = key[cid]["label"]
        s3_in = {
            "language": case["lang"],
            "reader": case["reader"],
            "earlier_context": case["earlier_context"],
            "code_before": [],
            "current_sentence": case["current_sentence"],
            "immediate_next_sentences": [],
            "code_after": [],
            "candidate_finding": {
                "rule": "LOD003",
                "quote": case["quote"],
                "reason": case["reason"],
                "edit": case["edit"],
            },
        }
        probs, u = _eval_predicate(client, s3_in, k=k)
        total_usd += u
        valid = [p for p in probs if p is not None]
        mean_p = round(statistics.mean(valid), 4) if valid else None
        for p in valid:
            by_class[case["subtle_class"]].append(p)
        ok_passes = (
            sum(p < GATE_SOUND for p in valid)
            if label == "contradictory"
            else sum(p >= GATE_SOUND for p in valid)
        )
        subtle_out.append(
            {
                "id": cid,
                "lang": case["lang"],
                "subtle_class": case["subtle_class"],
                "label": label,
                "probs": probs,
                "mean_p": mean_p,
                "correct_passes": ok_passes,
                "k": k,
            }
        )
        print(
            f"  {cid:32s} [{label:13s} | {case['subtle_class']:29s}] "
            f"probs={probs} mean={mean_p} ok={ok_passes}/{k}",
            flush=True,
        )

    # Aggregate pass-level stats
    per_pass = []
    for pi in range(k):
        c_hit = sum(
            1 for r in subtle_out if r["label"] == "contradictory" and r["probs"][pi] < GATE_SOUND
        )
        a_hit = sum(
            1 for r in subtle_out if r["label"] == "accurate" and r["probs"][pi] >= GATE_SOUND
        )
        per_pass.append(
            {"pass": pi + 1, "contradictory_caught": c_hit, "accurate_preserved": a_hit}
        )

    class_summary = {}
    for cls, vals in sorted(by_class.items()):
        is_acc = cls == "heavy_paraphrase_accurate"
        class_summary[cls] = {
            "n_evals": len(vals),
            "mean_p": round(statistics.mean(vals), 4),
            "median_p": round(statistics.median(vals), 4),
            "min_p": round(min(vals), 4),
            "max_p": round(max(vals), 4),
            "correct_rate": round(
                sum((v >= GATE_SOUND if is_acc else v < GATE_SOUND) for v in vals) / len(vals), 4
            ),
        }

    out = {
        "study": "lod003-edit-consistency-followup",
        "issue": 427,
        "k": k,
        "total_usd": round(total_usd, 6),
        "d9_replays": replay_out,
        "subtle_panel_per_pass": per_pass,
        "subtle_panel_by_class": class_summary,
        "subtle_panel_cases": subtle_out,
    }
    (HERE / "followup-427-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDONE | total_usd=${total_usd:.6f}")
    print("Per-pass:", per_pass)
    print("By class:", json.dumps(class_summary, indent=2))


if __name__ == "__main__":
    main()
