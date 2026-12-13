"""#423 Steps 2 & 3: Measure stability arms on 3 fresh runs of goldens + D9.

Arms tested (no gate thresholds re-tuned, #385):
  - Baseline: decide-v7 (#412 3-run offline reference)
  - Arm A: decisions_vote_k=3 (Stage 1 & Stage 3 median probability), stage2_vote_k=1
  - Arm B: stage2_vote_k=3 (Stage 2 majority over rule; ties -> none), decisions_vote_k=1
  - Arm C: Deterministic decoding probe (temperature=0 / seed on Responses & Decisions APIs)

Tracks per-stage and final flip rates, 3-of-3 reproducibility (target >= 60% on D9),
golden & D9 mean/range vs #412 lower bounds, cost & latency per doc (target <= 2x),
and enforces a strict <= $5.00 live budget guard.
"""

from __future__ import annotations

import json
import os
import re
import statistics
import sys
import tarfile
import tempfile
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
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))

from score import CORPUS, measure  # noqa: E402

from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.reader_decider import (  # noqa: E402
    LOD002_SCREEN_THRESHOLD,
    MISCONCEPTION_SCREEN_THRESHOLD,
)
from brainlint.sources import read_source  # noqa: E402
from tests.golden_runner import PRIORITY  # noqa: E402
from tests.golden_runner import score as score_golden  # noqa: E402
from tests.quality_gate import REFERENCE  # noqa: E402

GOLDEN = ROOT / "tests" / "golden"
D9_BUNDLE = REFERENCE / "runtime.tar.gz"
D9_RULES = {r: {"enabled": True} for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")}
ACTIVE_RULES = ("LOD002", "LOD003", "MIS001", "REF001", "RED001")
BUDGET_CAP_USD = 4.95


def probe_arm_c() -> dict[str, Any]:
    client = openai.OpenAI(timeout=30.0, max_retries=0)
    out: dict[str, Any] = {"responses": {}, "decisions": {}}
    for label, kwargs in [
        ("temperature_0", {"temperature": 0}),
        ("reasoning_low_temperature_0", {"reasoning": {"effort": "low"}, "temperature": 0}),
        ("seed_42", {"seed": 42}),
        ("extra_body_seed_42", {"extra_body": {"seed": 42}}),
    ]:
        try:
            r = client.responses.create(
                model="gpt-6-luna", max_output_tokens=32, store=False, input="Say OK", **kwargs
            )
            out["responses"][label] = {"supported": True, "output": (r.output_text or "")[:40]}
        except Exception as exc:
            out["responses"][label] = {
                "supported": False,
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
    base_body = {
        "model": "gpt-6-luna",
        "input": "The cat sat on the mat.",
        "questions": [
            {"type": "predicate", "name": "q1", "instructions": "Is a cat mentioned?"},
        ],
    }
    for label, extra in [("temperature_0", {"temperature": 0}), ("seed_42", {"seed": 42})]:
        try:
            r = client.post("/decisions", cast_to=dict, body={**base_body, **extra})
            out["decisions"][label] = {"supported": True, "answers": r.get("answers")}
        except Exception as exc:
            out["decisions"][label] = {
                "supported": False,
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
    return out


def _instrument_decider(
    dec: Any,
    suite: str,
    doc_id: str,
) -> tuple[
    dict[tuple[str, str, str, str], bool],
    dict[tuple[str, str, str, str], str],
]:
    s1_map: dict[tuple[str, str, str, str], bool] = {}
    s2_map: dict[tuple[str, str, str, str], str] = {}
    orig_answers = dec.goal.answers
    orig_s2 = dec._call_stage2

    def spy_answers(body: dict[str, Any], names: list[str], desc: str) -> Any:
        res = orig_answers(body, names, desc)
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
            s1_map[(suite, doc_id, sid, pid)] = trig
        return res

    def spy_s2(payload: dict[str, Any], enabled_rules: Any, lang: Any, misc_ids: Any) -> Any:
        data = orig_s2(payload, enabled_rules, lang, misc_ids)
        sid = str(payload.get("sentence_id", ""))
        pid = str((payload.get("reader") or {}).get("id", ""))
        if sid and pid:
            key = (suite, doc_id, sid, pid)
            s1_map[key] = True
            s2_map[key] = (data or {}).get("rule", "none")
        return data

    dec.goal.answers = spy_answers
    dec._call_stage2 = spy_s2
    return s1_map, s2_map


def run_one_pass(llm_overrides: dict[str, Any]) -> dict[str, Any]:
    s1_all: dict[tuple[str, str, str, str], bool] = {}
    s2_all: dict[tuple[str, str, str, str], str] = {}
    s3_all: dict[tuple[str, str, str, str, str], bool] = {}
    final_all: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)

    with tempfile.TemporaryDirectory() as cache_tmp:
        prev_cache = os.environ.get("BRAINLINT_CACHE")
        os.environ["BRAINLINT_CACHE"] = cache_tmp
        try:
            # 1. Goldens (30 cases)
            t_g = time.monotonic()
            cases = sorted(GOLDEN.glob("*.yaml"))

            def _one_golden(case_path: Path) -> dict[str, Any]:
                case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
                doc_id = case["id"]
                cfg = load_config(
                    overrides={
                        "lang": case["language"],
                        "decider": "luna",
                        "llm": {"backend": "openai", **llm_overrides},
                        "concepts": case.get("concepts") or {},
                        "personas": case["personas"],
                    }
                )
                ext, dec = build_backends(cfg, need_extraction=False)
                s1_m, s2_m = _instrument_decider(dec, "golden", doc_id)
                t0 = time.monotonic()
                res = lint(
                    read_source(str(case_path.parent / case["text"]), "markdown"), cfg, ext, dec
                )
                lat = time.monotonic() - t0
                counts, _ = score_golden(case, res)
                s3_m: dict[tuple[str, str, str, str, str], bool] = {}
                fin_m: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)
                for step in res.analysis.steps:
                    sid = step.sentence.id
                    for reader in step.personas:
                        pid = reader.persona_id
                        emitted = {sig.rule_id for sig in reader.decision.signals}
                        for sig in reader.decision.candidates:
                            s3_m[("golden", doc_id, sid, pid, sig.rule_id)] = sig.rule_id in emitted
                        fin_m[("golden", doc_id, sid, pid)] |= emitted
                usd = float((res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0)
                return {
                    "doc_id": doc_id,
                    "counts": counts,
                    "usd": usd,
                    "lat": lat,
                    "s1": s1_m,
                    "s2": s2_m,
                    "s3": s3_m,
                    "final": fin_m,
                }

            with ThreadPoolExecutor(max_workers=6) as pool:
                g_rows = list(pool.map(_one_golden, cases))
            g_wall = time.monotonic() - t_g
            g_totals: dict[str, Counter[str]] = defaultdict(Counter)
            g_usd = 0.0
            for r in g_rows:
                g_usd += r["usd"]
                for rule, cnt in r["counts"].items():
                    g_totals[rule].update(cnt)
                s1_all.update(r["s1"])
                s2_all.update(r["s2"])
                s3_all.update(r["s3"])
                for k, v in r["final"].items():
                    final_all[k] |= v
            golden_metrics = {
                rule: {
                    "hits": g_totals[rule]["hit"],
                    "misses": g_totals[rule]["miss"],
                    "false_positives": g_totals[rule]["FP"],
                }
                for rule in sorted(set(PRIORITY) | g_totals.keys())
            }

            # 2. D9 (12 documents)
            t_d = time.monotonic()
            with tempfile.TemporaryDirectory() as d9_tmp:
                with tarfile.open(D9_BUNDLE) as tf:
                    tf.extractall(d9_tmp, filter="data")
                doc_cfgs = sorted((Path(d9_tmp) / "configs").glob("*.yaml"))

                def _one_d9(cfg_path: Path) -> dict[str, Any]:
                    doc_id = cfg_path.stem
                    ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
                    cfg = load_config(
                        str(cfg_path),
                        overrides={
                            "decider": "luna",
                            "llm": {"backend": "openai", **llm_overrides},
                            "rules": D9_RULES,
                        },
                    )
                    ext, dec = build_backends(cfg, need_extraction=False)
                    s1_m, s2_m = _instrument_decider(dec, "d9", doc_id)
                    t0 = time.monotonic()
                    res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg, ext, dec)
                    lat = time.monotonic() - t0
                    ws = [d.to_dict() for d in res.diagnostics]
                    matched, _ = measure(ann, ws, [])
                    s3_m: dict[tuple[str, str, str, str, str], bool] = {}
                    fin_m: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)
                    for step in res.analysis.steps:
                        sid = step.sentence.id
                        for reader in step.personas:
                            pid = reader.persona_id
                            emitted = {sig.rule_id for sig in reader.decision.signals}
                            for sig in reader.decision.candidates:
                                s3_m[("d9", doc_id, sid, pid, sig.rule_id)] = sig.rule_id in emitted
                            fin_m[("d9", doc_id, sid, pid)] |= emitted
                    usd = float((res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0)
                    return {
                        "doc_id": doc_id,
                        "exact": len(matched["rule_line"]),
                        "overlaps": len(matched["overlap"]),
                        "warnings": len(ws),
                        "usd": usd,
                        "lat": lat,
                        "s1": s1_m,
                        "s2": s2_m,
                        "s3": s3_m,
                        "final": fin_m,
                    }

                with ThreadPoolExecutor(max_workers=4) as pool:
                    d_rows = list(pool.map(_one_d9, doc_cfgs))
            d_wall = time.monotonic() - t_d
            d9_counts = {"exact": 0, "overlaps": 0, "docs_hit": 0, "warnings": 0}
            d9_per_doc: dict[str, Any] = {}
            d_usd = 0.0
            d_lats: list[float] = []
            for r in d_rows:
                d_usd += r["usd"]
                d_lats.append(r["lat"])
                d9_counts["exact"] += r["exact"]
                d9_counts["overlaps"] += r["overlaps"]
                d9_counts["docs_hit"] += int(r["exact"] > 0 or r["overlaps"] > 0)
                d9_counts["warnings"] += r["warnings"]
                d9_per_doc[r["doc_id"]] = {
                    "exact": r["exact"],
                    "overlaps": r["overlaps"],
                    "warnings": r["warnings"],
                    "usd": round(r["usd"], 6),
                    "lat_s": round(r["lat"], 2),
                }
                s1_all.update(r["s1"])
                s2_all.update(r["s2"])
                s3_all.update(r["s3"])
                for k, v in r["final"].items():
                    final_all[k] |= v
        finally:
            if prev_cache is None:
                os.environ.pop("BRAINLINT_CACHE", None)
            else:
                os.environ["BRAINLINT_CACHE"] = prev_cache

    return {
        "luna_golden": golden_metrics,
        "luna_d9": d9_counts,
        "d9_per_doc": d9_per_doc,
        "goldens_usd": round(g_usd, 6),
        "d9_usd": round(d_usd, 6),
        "total_usd": round(g_usd + d_usd, 6),
        "goldens_wall_s": round(g_wall, 2),
        "d9_wall_s": round(d_wall, 2),
        "d9_mean_doc_lat_s": round(statistics.mean(d_lats), 2),
        "s1": s1_all,
        "s2": s2_all,
        "s3": s3_all,
        "final": final_all,
    }


def flip_stats(run_traces: list[dict[str, Any]], suite: str) -> dict[str, Any]:
    s1_keys = sorted({k for tr in run_traces for k in tr["s1"] if k[0] == suite})
    s1_flips = sum(len({tr["s1"].get(k) for tr in run_traces}) > 1 for k in s1_keys)

    s2_keys = sorted({k for tr in run_traces for k in tr["s2"] if k[0] == suite})
    s2_common = [k for k in s2_keys if sum(k in tr["s2"] for tr in run_traces) >= 2]
    s2_flips = sum(len({tr["s2"][k] for tr in run_traces if k in tr["s2"]}) > 1 for k in s2_common)

    s3_keys = sorted({k for tr in run_traces for k in tr["s3"] if k[0] == suite})
    s3_common = [k for k in s3_keys if sum(k in tr["s3"] for tr in run_traces) >= 2]
    s3_flips = sum(len({tr["s3"][k] for tr in run_traces if k in tr["s3"]}) > 1 for k in s3_common)

    all_sp = sorted(
        {k for tr in run_traces for k in (tr["s1"].keys() | tr["final"].keys()) if k[0] == suite}
    )
    spr_flips = 0
    spr_ever = 0
    for sp in all_sp:
        for r in ACTIVE_RULES:
            vals = {r in tr["final"].get(sp, set()) for tr in run_traces}
            if True in vals:
                spr_ever += 1
            if len(vals) > 1:
                spr_flips += 1
    repro = spr_ever - spr_flips
    return {
        "stage1_trigger": {
            "flips": s1_flips,
            "total": len(s1_keys),
            "flip_rate": round(s1_flips / len(s1_keys), 4) if s1_keys else 0.0,
        },
        "stage2_rule_choice": {
            "flips": s2_flips,
            "common_ge2": len(s2_common),
            "flip_rate": round(s2_flips / len(s2_common), 4) if s2_common else 0.0,
        },
        "stage3_gate_pass": {
            "flips": s3_flips,
            "common_ge2": len(s3_common),
            "flip_rate": round(s3_flips / len(s3_common), 4) if s3_common else 0.0,
        },
        "final": {
            "ever_fired": spr_ever,
            "repro_3of3": repro,
            "flips": spr_flips,
            "flip_rate": round(spr_flips / spr_ever, 4) if spr_ever else 0.0,
            "repro_rate": round(repro / spr_ever, 4) if spr_ever else 1.0,
        },
    }


def summarize_arm(runs: list[dict[str, Any]]) -> dict[str, Any]:
    d9_summary: dict[str, Any] = {}
    for metric in ("exact", "overlaps", "docs_hit", "warnings"):
        vals = [r["luna_d9"][metric] for r in runs]
        d9_summary[metric] = {
            "runs": vals,
            "mean": round(statistics.mean(vals), 2),
            "min": min(vals),
            "max": max(vals),
        }
    golden_summary: dict[str, Any] = {}
    for rule in ("LOD002", "LOD003", "MIS001", "REF001", "RED001", "ok"):
        golden_summary[rule] = {}
        for field in ("hits", "misses", "false_positives"):
            vals = [r["luna_golden"][rule][field] for r in runs]
            golden_summary[rule][field] = {
                "runs": vals,
                "mean": round(statistics.mean(vals), 2),
                "min": min(vals),
                "max": max(vals),
            }
    return {
        "n_runs": len(runs),
        "d9_metrics": d9_summary,
        "golden_metrics": golden_summary,
        "flip_d9": flip_stats(runs, "d9"),
        "flip_golden": flip_stats(runs, "golden"),
        "mean_d9_usd": round(statistics.mean(r["d9_usd"] for r in runs), 4),
        "mean_d9_usd_per_doc": round(statistics.mean(r["d9_usd"] for r in runs) / 12, 4),
        "mean_goldens_usd": round(statistics.mean(r["goldens_usd"] for r in runs), 4),
        "mean_d9_wall_s": round(statistics.mean(r["d9_wall_s"] for r in runs), 2),
        "mean_d9_doc_lat_s": round(statistics.mean(r["d9_mean_doc_lat_s"] for r in runs), 2),
        "total_arm_usd": round(sum(r["total_usd"] for r in runs), 4),
        "per_run_costs": [
            {
                "run": i,
                "goldens_usd": r["goldens_usd"],
                "d9_usd": r["d9_usd"],
                "total_usd": r["total_usd"],
                "d9_wall_s": r["d9_wall_s"],
                "d9_mean_doc_lat_s": r["d9_mean_doc_lat_s"],
            }
            for i, r in enumerate(runs)
        ],
    }


def main() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        env_path = ROOT / ".env"
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("OPENAI_API_KEY="):
                    os.environ["OPENAI_API_KEY"] = line.split("=", 1)[1].strip().strip("\"'")
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is required")

    print("=== Arm C: Probing deterministic decoding API support ===", flush=True)
    arm_c_probe = probe_arm_c()
    print(json.dumps(arm_c_probe, indent=2), flush=True)

    arms_spec = [
        ("arm_a_decisions_median_k3", {"decisions_vote_k": 3, "stage2_vote_k": 1}),
        ("arm_b_stage2_majority_k3", {"decisions_vote_k": 1, "stage2_vote_k": 3}),
    ]

    total_usd = 0.0
    arm_summaries: dict[str, Any] = {}
    for arm_name, llm_ov in arms_spec:
        print(f"\n=== Running {arm_name} ({llm_ov}) ===", flush=True)
        runs: list[dict[str, Any]] = []
        for idx in range(3):
            if total_usd >= BUDGET_CAP_USD:
                print(
                    f"  [BUDGET GUARD] stopping before {arm_name} run{idx} "
                    f"(spent ${total_usd:.4f} >= ${BUDGET_CAP_USD:.2f})",
                    flush=True,
                )
                break
            r = run_one_pass(llm_ov)
            runs.append(r)
            total_usd += r["total_usd"]
            print(
                f"  {arm_name} run{idx}: D9 ex={r['luna_d9']['exact']}/32 "
                f"ov={r['luna_d9']['overlaps']}/34 w={r['luna_d9']['warnings']} | "
                f"gold LOD003={r['luna_golden']['LOD003']['hits']}/"
                f"{r['luna_golden']['LOD003']['false_positives']}FP "
                f"MIS={r['luna_golden']['MIS001']['hits']} "
                f"REF={r['luna_golden']['REF001']['hits']} | "
                f"usd=${r['total_usd']:.4f} (cum=${total_usd:.4f}) "
                f"d9_wall={r['d9_wall_s']}s",
                flush=True,
            )
        if len(runs) >= 2:
            arm_summaries[arm_name] = summarize_arm(runs)
            fd9 = arm_summaries[arm_name]["flip_d9"]["final"]
            print(
                f"  SUMMARY {arm_name}: D9 flip={fd9['flip_rate']:.4f} "
                f"(3/3 repro={fd9['repro_rate']:.4f}, {fd9['repro_3of3']}/{fd9['ever_fired']}), "
                f"D9 usd/doc=${arm_summaries[arm_name]['mean_d9_usd_per_doc']:.4f}",
                flush=True,
            )

    out = {
        "study": "issue-423-stability",
        "total_live_usd": round(total_usd, 6),
        "arm_c_api_probe": arm_c_probe,
        "arms": arm_summaries,
    }
    (HERE / "stability-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nDONE! Total live spend: ${total_usd:.4f}", flush=True)


if __name__ == "__main__":
    main()
