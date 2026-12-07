"""Measure run-to-run variance of the #381 LunaDecider recordings (#412).

Records two fresh uncached runs (run1, run2) of all 30 goldens and 12 D9 documents on current
`main` (without modifying `tests/fixtures/luna_gate/` or `qa/baseline/quality.json`), then
replays run0 (committed #381 recordings), run1, and run2 offline to report:
  - 3-run values and range (min..max, span) for every `luna_golden` and `luna_d9` metric;
  - Flip rates across the 3 runs for Stage 1 (trigger), Stage 2 (rule choice), Stage 3 (gate
    pass), and final `(doc, sentence, persona, rule)` emissions.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS, measure  # noqa: E402

from brainlint.backends import (  # noqa: E402
    RecordedExtraction,
    Recorder,
    ReplayFixture,
    build_backends,
)
from brainlint.config import load_config  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.reader_decider import (  # noqa: E402
    LOD002_SCREEN_THRESHOLD,
    MISCONCEPTION_SCREEN_THRESHOLD,
    LunaDecider,
)
from brainlint.sources import read_source  # noqa: E402
from tests.golden_runner import PRIORITY  # noqa: E402
from tests.golden_runner import score as score_golden  # noqa: E402
from tests.quality_gate import (  # noqa: E402
    LUNA_D9_ARCHIVE,
    LUNA_GOLDENS_ARCHIVE,
    REFERENCE,
)

GOLDEN = ROOT / "tests" / "golden"
D9_BUNDLE = REFERENCE / "runtime.tar.gz"
D9_RULES = {r: {"enabled": True} for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")}


def _fixture_bytes(
    *,
    source: str,
    config: Any,
    records: list[RecordedExtraction],
    goal_responses: dict[str, Any],
    reader_decisions: dict[str, Any],
) -> bytes:
    provenance = {
        "backend": config.backend,
        "decider": "luna",
        "lang": config.lang,
        "date": date.today().isoformat(),
        "model": str(config.llm["model"]),
        "reasoning_effort": str(config.llm.get("reasoning_effort")),
    }
    fixture = ReplayFixture(
        source=source,
        recorded_with=provenance,
        extractions=records,
        goal_responses=goal_responses,
        reader_decisions=reader_decisions,
    )
    payload = fixture.model_dump(mode="json", exclude_none=True)
    return (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _write_archive(path: Path, entries: list[tuple[str, bytes]]) -> None:
    with tarfile.open(path, "w:gz") as archive:
        for name, raw in sorted(entries):
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            info.mtime = 0
            archive.addfile(info, io.BytesIO(raw))


def _record_one_golden(case_path: Path) -> tuple[str, bytes, float]:
    case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
    cfg = load_config(
        overrides={
            "lang": case["language"],
            "decider": "luna",
            "llm": {"backend": "openai"},
            "concepts": case.get("concepts") or {},
            "personas": case["personas"],
        }
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    records: list[RecordedExtraction] = []
    text_path = case_path.parent / case["text"]
    res = lint(read_source(str(text_path), "markdown"), cfg, Recorder(ext, records), dec)
    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
    raw = _fixture_bytes(
        source=text_path.relative_to(ROOT).as_posix(),
        config=cfg,
        records=records,
        goal_responses=dec.goal.responses if dec.goal else {},
        reader_decisions=dec.responses,
    )
    return f"{case['id']}.json", raw, usd


def _record_one_d9(cfg_path: Path) -> tuple[str, bytes, float]:
    doc_id = cfg_path.stem
    md_path = CORPUS / f"{doc_id}.md"
    cfg = load_config(
        str(cfg_path),
        overrides={
            "decider": "luna",
            "llm": {"backend": "openai"},
            "rules": D9_RULES,
        },
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    records: list[RecordedExtraction] = []
    res = lint(read_source(str(md_path), "markdown"), cfg, Recorder(ext, records), dec)
    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
    raw = _fixture_bytes(
        source=f"{doc_id}.md",
        config=cfg,
        records=records,
        goal_responses=dec.goal.responses if dec.goal else {},
        reader_decisions=dec.responses,
    )
    return f"{doc_id}.json", raw, usd


def record_fresh_run(run_label: str) -> dict[str, float]:
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as cache_tmp:
        prev_cache = os.environ.get("BRAINLINT_CACHE")
        os.environ["BRAINLINT_CACHE"] = cache_tmp
        try:
            cases = sorted(GOLDEN.glob("*.yaml"))
            with ThreadPoolExecutor(max_workers=6) as pool:
                g_rows = list(pool.map(_record_one_golden, cases))
            _write_archive(HERE / f"{run_label}-goldens.tar.gz", [(n, b) for n, b, _ in g_rows])
            g_usd = sum(u for _, _, u in g_rows)
            print(
                f"[{run_label}] goldens done: ${g_usd:.4f} ({time.monotonic() - t0:.1f}s)",
                flush=True,
            )

            t1 = time.monotonic()
            with tempfile.TemporaryDirectory() as d9_tmp:
                with tarfile.open(D9_BUNDLE) as tf:
                    tf.extractall(d9_tmp, filter="data")
                doc_configs = sorted((Path(d9_tmp) / "configs").glob("*.yaml"))
                with ThreadPoolExecutor(max_workers=4) as pool:
                    d_rows = list(pool.map(_record_one_d9, doc_configs))
            _write_archive(HERE / f"{run_label}-d9.tar.gz", [(n, b) for n, b, _ in d_rows])
            d_usd = sum(u for _, _, u in d_rows)
            print(f"[{run_label}] d9 done: ${d_usd:.4f} ({time.monotonic() - t1:.1f}s)", flush=True)
        finally:
            if prev_cache is None:
                os.environ.pop("BRAINLINT_CACHE", None)
            else:
                os.environ["BRAINLINT_CACHE"] = prev_cache
    return {
        "goldens_usd": round(g_usd, 6),
        "d9_usd": round(d_usd, 6),
        "total_usd": round(g_usd + d_usd, 6),
        "elapsed_s": round(time.monotonic() - t0, 2),
    }


def _replay_trace(goldens_archive: Path, d9_archive: Path) -> dict[str, Any]:
    """Replay one run offline and capture metrics + Stage 1/2/3/final per-cell traces."""
    s1_map: dict[tuple[str, str, str, str], bool] = {}  # (suite, doc, sid, pid) -> triggered
    s2_map: dict[tuple[str, str, str, str], str] = {}  # (suite, doc, sid, pid) -> rule or "none"
    s3_map: dict[tuple[str, str, str, str, str], bool] = {}  # (suite, doc, sid, pid, rule) -> pass
    final_cells: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)

    cur_suite = ""
    cur_doc = ""
    cur_s2_key: list[tuple[str, str, str, str]] = []

    orig_answers = DecisionsBackend.answers
    orig_s2 = LunaDecider._call_stage2

    def spy_answers(self, body, names, desc):
        res = orig_answers(self, body, names, desc)
        m1 = re.match(r"stage1 screen for (\S+), (\S+)", desc)
        if m1:
            sid, pid = m1.group(1), m1.group(2)
            rule_max = max(
                (p for k, p in res.items() if k != "stumble" and p is not None), default=0.0
            )
            stumble_p = res.get("stumble") or 0.0
            mis_p = res.get("MIS001") or 0.0
            lod2_p = res.get("LOD002") or 0.0
            trig = (
                rule_max >= 0.70
                or stumble_p >= 0.70
                or ("MIS001" in res and mis_p >= MISCONCEPTION_SCREEN_THRESHOLD)
                or ("LOD002" in res and lod2_p >= LOD002_SCREEN_THRESHOLD)
            )
            s1_map[(cur_suite, cur_doc, sid, pid)] = trig
            cur_s2_key[:] = [(cur_suite, cur_doc, sid, pid)]
        return res

    def spy_s2(self, payload, enabled_rules, lang, misconception_ids):
        data = orig_s2(self, payload, enabled_rules, lang, misconception_ids)
        if cur_s2_key:
            key = cur_s2_key[0]
            s1_map[key] = True  # covers explicit_unknown_hit bypass too
            s2_map[key] = (data or {}).get("rule", "none")
        return data

    DecisionsBackend.answers = spy_answers
    LunaDecider._call_stage2 = spy_s2

    try:
        # 1. Goldens
        cur_suite = "golden"
        g_totals: dict[str, Counter] = defaultdict(Counter)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with tarfile.open(goldens_archive) as tf:
                tf.extractall(root, filter="data")
            for case_path in sorted(GOLDEN.glob("*.yaml")):
                case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
                cur_doc = case["id"]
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
                # Run with 1 worker to keep spy_s2 key deterministic
                res = lint(read_source(str(case_path.parent / case["text"]), "markdown"), cfg)
                counts, _ = score_golden(case, res)
                for rule, counter in counts.items():
                    g_totals[rule].update(counter)
                # Inspect step-level Stage 3 pass/withdraw and final emissions
                for step in res.analysis.steps:
                    sid = step.sentence.id
                    for reader in step.personas:
                        pid = reader.persona_id
                        dec = reader.decision
                        emitted = {sig.rule_id for sig in dec.signals}
                        for sig in dec.candidates:
                            s3_map[("golden", cur_doc, sid, pid, sig.rule_id)] = (
                                sig.rule_id in emitted
                            )
                        final_cells[("golden", cur_doc, sid, pid)] |= emitted

        golden_metrics = {
            rule: {
                "hits": g_totals[rule]["hit"],
                "misses": g_totals[rule]["miss"],
                "false_positives": g_totals[rule]["FP"],
            }
            for rule in sorted(set(PRIORITY) | g_totals.keys())
        }

        # 2. D9
        cur_suite = "d9"
        d9_counts = {"exact": 0, "overlaps": 0, "docs_hit": 0, "warnings": 0}
        d9_per_doc: dict[str, dict[str, int]] = {}
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d9_root = root / "d9"
            rec_root = root / "rec"
            d9_root.mkdir()
            rec_root.mkdir()
            with tarfile.open(D9_BUNDLE) as tf:
                tf.extractall(d9_root, filter="data")
            with tarfile.open(d9_archive) as tf:
                tf.extractall(rec_root, filter="data")
            for cfg_path in sorted((d9_root / "configs").glob("*.yaml")):
                doc_id = cfg_path.stem
                cur_doc = doc_id
                ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
                cfg = load_config(
                    str(cfg_path),
                    overrides={
                        "decider": "luna",
                        "llm": {
                            "backend": "replay",
                            "fixtures": str(rec_root / f"{doc_id}.json"),
                        },
                        "rules": D9_RULES,
                    },
                )
                res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg)
                warnings = [d.to_dict() for d in res.diagnostics]
                matched, _ = measure(ann, warnings, [])
                ex = len(matched["rule_line"])
                ov = len(matched["overlap"])
                d9_counts["exact"] += ex
                d9_counts["overlaps"] += ov
                d9_counts["docs_hit"] += int(ex > 0 or ov > 0)
                d9_counts["warnings"] += len(warnings)
                d9_per_doc[doc_id] = {"exact": ex, "overlaps": ov, "warnings": len(warnings)}

                for step in res.analysis.steps:
                    sid = step.sentence.id
                    for reader in step.personas:
                        pid = reader.persona_id
                        dec = reader.decision
                        emitted = {sig.rule_id for sig in dec.signals}
                        for sig in dec.candidates:
                            s3_map[("d9", cur_doc, sid, pid, sig.rule_id)] = sig.rule_id in emitted
                        final_cells[("d9", cur_doc, sid, pid)] |= emitted
    finally:
        DecisionsBackend.answers = orig_answers
        LunaDecider._call_stage2 = orig_s2

    return {
        "luna_golden": golden_metrics,
        "luna_d9": d9_counts,
        "d9_per_doc": d9_per_doc,
        "s1": s1_map,
        "s2": s2_map,
        "s3": s3_map,
        "final": final_cells,
    }


def _flip_stats(run_traces: list[dict[str, Any]], suite: str) -> dict[str, Any]:
    # Stage 1 trigger flip rate over all (doc, sid, pid) cells
    s1_keys = sorted({k for tr in run_traces for k in tr["s1"] if k[0] == suite})
    s1_flips = sum(len({tr["s1"].get(k) for tr in run_traces}) > 1 for k in s1_keys)

    # Stage 2 rule choice flip rate over cells reaching Stage 2 in >=2 runs
    s2_keys = sorted({k for tr in run_traces for k in tr["s2"] if k[0] == suite})
    s2_common = [k for k in s2_keys if sum(k in tr["s2"] for tr in run_traces) >= 2]
    s2_flips = sum(len({tr["s2"][k] for tr in run_traces if k in tr["s2"]}) > 1 for k in s2_common)

    # Stage 3 gate pass flip rate over (doc, sid, pid, rule) cells reaching Stage 3 in >=2 runs
    s3_keys = sorted({k for tr in run_traces for k in tr["s3"] if k[0] == suite})
    s3_common = [k for k in s3_keys if sum(k in tr["s3"] for tr in run_traces) >= 2]
    s3_flips = sum(len({tr["s3"][k] for tr in run_traces if k in tr["s3"]}) > 1 for k in s3_common)

    # Final sentence x persona x rule cell flip rate (over all 5 active rules)
    active_rules = ("LOD002", "LOD003", "MIS001", "REF001", "RED001")
    all_sp = sorted(
        {k for tr in run_traces for k in (tr["s1"].keys() | tr["final"].keys()) if k[0] == suite}
    )
    spr_total = len(all_sp) * len(active_rules)
    spr_flips = 0
    spr_ever_fired = 0
    for sp in all_sp:
        for r in active_rules:
            vals = {r in tr["final"].get(sp, set()) for tr in run_traces}
            if True in vals:
                spr_ever_fired += 1
            if len(vals) > 1:
                spr_flips += 1

    return {
        "stage1_trigger": {
            "flips": s1_flips,
            "total_cells": len(s1_keys),
            "flip_rate": round(s1_flips / len(s1_keys), 4) if s1_keys else 0.0,
        },
        "stage2_rule_choice": {
            "flips": s2_flips,
            "common_cells_ge2": len(s2_common),
            "flip_rate": round(s2_flips / len(s2_common), 4) if s2_common else 0.0,
        },
        "stage3_gate_pass": {
            "flips": s3_flips,
            "common_cells_ge2": len(s3_common),
            "flip_rate": round(s3_flips / len(s3_common), 4) if s3_common else 0.0,
        },
        "final_sentence_persona_rule": {
            "flips": spr_flips,
            "total_cells": spr_total,
            "flip_rate_all_cells": round(spr_flips / spr_total, 4) if spr_total else 0.0,
            "ever_fired_cells": spr_ever_fired,
            "flip_rate_among_fired": (
                round(spr_flips / spr_ever_fired, 4) if spr_ever_fired else 0.0
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--analyze-only", action="store_true")
    args = parser.parse_args()

    # Force single worker inside LunaDecider.decide_batch during replay so s2 spy is exact
    import brainlint.reader_decider as rd

    costs: dict[str, Any] = {}
    if not args.analyze_only:
        costs["run1"] = record_fresh_run("run1")
        costs["run2"] = record_fresh_run("run2")

    orig_mw = rd.MAX_WORKERS
    rd.MAX_WORKERS = 1
    try:
        traces = [
            _replay_trace(LUNA_GOLDENS_ARCHIVE, LUNA_D9_ARCHIVE),
            _replay_trace(HERE / "run1-goldens.tar.gz", HERE / "run1-d9.tar.gz"),
            _replay_trace(HERE / "run2-goldens.tar.gz", HERE / "run2-d9.tar.gz"),
        ]
    finally:
        rd.MAX_WORKERS = orig_mw

    # Build 3-run metric tables
    golden_table: dict[str, dict[str, Any]] = {}
    rules = sorted(traces[0]["luna_golden"].keys())
    for rule in rules:
        golden_table[rule] = {}
        for field in ("hits", "misses", "false_positives"):
            vals = [tr["luna_golden"][rule][field] for tr in traces]
            golden_table[rule][field] = {
                "runs": vals,
                "min": min(vals),
                "max": max(vals),
                "span": max(vals) - min(vals),
            }

    d9_table: dict[str, Any] = {}
    for field in ("exact", "overlaps", "docs_hit", "warnings"):
        vals = [tr["luna_d9"][field] for tr in traces]
        d9_table[field] = {
            "runs": vals,
            "min": min(vals),
            "max": max(vals),
            "span": max(vals) - min(vals),
        }

    d9_doc_table: dict[str, Any] = {}
    for doc_id in sorted(traces[0]["d9_per_doc"].keys()):
        d9_doc_table[doc_id] = {
            field: [tr["d9_per_doc"][doc_id][field] for tr in traces]
            for field in ("exact", "overlaps", "warnings")
        }

    flips = {
        "golden": _flip_stats(traces, "golden"),
        "d9": _flip_stats(traces, "d9"),
    }

    out = {
        "study": "recording-noise",
        "issue": 412,
        "costs": costs,
        "total_usd": round(sum(c["total_usd"] for c in costs.values()), 6) if costs else None,
        "luna_golden": golden_table,
        "luna_d9": d9_table,
        "d9_per_doc": d9_doc_table,
        "flip_rates": flips,
    }
    (HERE / "noise-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n=== #412 3-RUN METRIC SUMMARY ===")
    if costs:
        print(f"Total live cost: ${out['total_usd']:.4f}")
    print("\n--- luna_golden ---")
    for r, row in golden_table.items():
        h = row["hits"]
        m = row["misses"]
        fp = row["false_positives"]
        if any(x["max"] > 0 for x in (h, fp)):
            print(
                f"  {r:8s} hits={h['runs']} (span {h['span']})  "
                f"miss={m['runs']}  fp={fp['runs']} (span {fp['span']})"
            )
    print("\n--- luna_d9 ---")
    for f, row in d9_table.items():
        print(
            f"  {f:10s} runs={row['runs']}  range={row['min']}..{row['max']} (span {row['span']})"
        )
    print("\n--- flip_rates ---")
    print(json.dumps(flips, indent=2))


if __name__ == "__main__":
    main()
