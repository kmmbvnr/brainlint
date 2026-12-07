"""Pre-locked sealed benchmark for #409 (Stage 2 per-rule split).

Compares 5 arms on 24 fresh EN/RU cases (8 distinct topics, blind pro/flash adjudicated key
SHA-256 locked before live calls):
  1. `decide_v7` (default `stage2_per_rule: false`), k = 3 uncached
  2. `per_rule_verbatim` (`stage2_per_rule: "verbatim"`), k = 3 uncached
  3. `per_rule_lod003_def` (`stage2_per_rule: "lod003_def"`), k = 3 uncached
  4. Standalone whole-document `gpt-6-astra` (reasoning effort: low), k = 1
  5. Standalone whole-document `gpt-6-luna` (reasoning effort: low), k = 1

Also supports `--golden-d9-diff` (runs 30 goldens + 12 D9 docs on the specified `stage2_per_rule`
mode without touching committed CI fixtures or baseline) to measure golden/D9 before -> after diff.
"""

from __future__ import annotations

import argparse
import json
import os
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
from brainlint.sources import make_source, read_source  # noqa: E402
from tests.golden_runner import PRIORITY  # noqa: E402
from tests.golden_runner import score as score_golden  # noqa: E402
from tests.quality_gate import REFERENCE  # noqa: E402
from tests.quality_gate import ROOT as TESTS_ROOT  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

WHOLE_DOC_PROMPT = {
    "en": (
        "You are reviewing this text for the specified reader. Identify the first location where "
        "the author should make an edit so this reader does not lose the thread (undefined term, "
        "missing connecting step, dangling back-reference, or unaddressed misconception), give the "
        "reason and a minimal edit. If no change is needed for this reader, abstain. Return the "
        "original 1-based line number, reason, and minimal edit in English. Do not rewrite the "
        "passage. To abstain, return line 0 and empty strings."
    ),
    "ru": (
        "Вы рецензируете этот текст для указанного читателя. Укажите первое место, где автору "
        "стоит внести изменение, чтобы читатель не потерял нить (необъяснённый термин, "
        "пропущенный шаг, висячая ссылка или заблуждение), причину и минимальную правку. Если "
        "изменения не нужны для этого читателя, воздержитесь. Верните номер исходной строки "
        "(с 1), причину и правку по-русски. Для воздержания верните 0 и пустые поля."
    ),
}

WHOLE_DOC_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["line", "reason", "edit"],
    "properties": {
        "line": {"type": "integer"},
        "reason": {"type": "string"},
        "edit": {"type": "string"},
    },
}


def numbered(text: str) -> str:
    return "\n".join(f"L{i}: {line}" for i, line in enumerate(text.splitlines(), 1))


def load_jobs(
    panel: dict[str, Any], key: dict[str, Any]
) -> list[tuple[str, dict[str, Any], str, dict[str, Any]]]:
    jobs = []
    for topic in panel["topics"]:
        p_by_id = {p["id"]: p for p in topic["personas"]}
        for vname in topic["variants"]:
            for pid, pdict in p_by_id.items():
                rid = f"{topic['id']}__{vname}__{pid}"
                if rid in key:
                    jobs.append((rid, topic, vname, pdict))
    return jobs


def run_cli_case(
    rid: str,
    topic: dict[str, Any],
    vname: str,
    persona: dict[str, Any],
    stage2_per_rule: bool | str,
) -> tuple[str, dict[str, Any]]:
    t0 = time.monotonic()
    p_full = {"load_ceiling": 2, "informativeness_floor": 0.15, **persona, "audience": "primary"}
    cfg = load_config(
        overrides={
            "lang": topic["lang"],
            "decider": "luna",
            "concepts": topic.get("concepts") or {},
            "personas": [p_full],
            "llm": {"backend": "openai", "stage2_per_rule": stage2_per_rule},
        }
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    res = lint(make_source(f"{rid}.md", topic["variants"][vname], "markdown"), cfg, ext, dec)
    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
    diags = [
        {
            "rule_id": d.rule_id,
            "severity": d.severity.value,
            "line": d.line,
            "message": d.message,
        }
        for d in res.diagnostics
    ]
    return rid, {
        "diagnostics": diags,
        "usd": round(usd, 6),
        "latency_s": round(time.monotonic() - t0, 3),
    }


def run_cli_pass(
    jobs: list[tuple[str, dict[str, Any], str, dict[str, Any]]],
    stage2_per_rule: bool | str,
    workers: int = 8,
) -> dict[str, dict[str, Any]]:
    with tempfile.TemporaryDirectory() as cache_tmp:
        prev = os.environ.get("BRAINLINT_CACHE")
        os.environ["BRAINLINT_CACHE"] = cache_tmp
        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [
                    pool.submit(run_cli_case, rid, topic, vname, p, stage2_per_rule)
                    for rid, topic, vname, p in jobs
                ]
                return dict(f.result() for f in futs)
        finally:
            if prev is None:
                os.environ.pop("BRAINLINT_CACHE", None)
            else:
                os.environ["BRAINLINT_CACHE"] = prev


def run_standalone(
    client: openai.OpenAI,
    model: str,
    rid: str,
    topic: dict[str, Any],
    vname: str,
    persona: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    t0 = time.monotonic()
    lang = topic["lang"]
    overlay = persona.get("overlay") or {}
    payload = {
        "reader": {
            "stereotype": persona["stereotype"],
            "goal": persona["goal"],
            "explicit_known": [k for k, v in overlay.items() if v >= 2],
            "explicit_unknown": [k for k, v in overlay.items() if v == 0],
            "active_misconceptions": persona.get("misconceptions") or [],
        },
        "passage": numbered(topic["variants"][vname]),
    }
    resp = client.responses.create(
        model=model,
        store=False,
        reasoning={"effort": "low"},
        max_output_tokens=600,
        input=[
            {"role": "system", "content": WHOLE_DOC_PROMPT[lang]},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "whole_doc_review",
                "strict": True,
                "schema": WHOLE_DOC_SCHEMA,
            }
        },
    )
    u = resp.usage
    in_t = int(getattr(u, "input_tokens", 0) or 0)
    det = getattr(u, "input_tokens_details", None)
    cached_t = int(getattr(det, "cached_tokens", 0) or 0)
    out_t = int(getattr(u, "output_tokens", 0) or 0)
    r_in, r_cache, r_out = RATES[model]
    usd = (max(0, in_t - cached_t) * r_in + cached_t * r_cache + out_t * r_out) / 1_000_000
    parsed = json.loads(resp.output_text or '{"line":0,"reason":"","edit":""}')
    return rid, {
        "line": int(parsed.get("line", 0)),
        "reason": parsed.get("reason", ""),
        "edit": parsed.get("edit", ""),
        "usd": round(usd, 6),
        "latency_s": round(time.monotonic() - t0, 3),
    }


def score_cli_pass(run: dict[str, dict[str, Any]], key: dict[str, Any]) -> dict[str, Any]:
    pos_hits = 0
    pos_total = 0
    ctrl_silent = 0
    ctrl_total = 0
    exp_silent = 0
    exp_total = 0
    emitted_cases = 0
    helpful_cases = 0
    rule_hits: Counter[str] = Counter()
    rule_total: Counter[str] = Counter()
    rule_fp: Counter[str] = Counter()
    cooccur_recovered = 0
    cooccur_total = 0
    same_sent_second_recovered = 0
    same_sent_total = 0

    for rid, k in key.items():
        diags = run[rid]["diagnostics"]
        if diags:
            emitted_cases += 1

        if k["expect"] == "none":
            if k["category"] == "expert_control":
                exp_total += 1
                if not diags:
                    exp_silent += 1
            else:
                ctrl_total += 1
                if not diags:
                    ctrl_silent += 1
            for d in diags:
                rule_fp[d["rule_id"]] += 1
        else:
            pos_total += 1
            exp_rules = set(k["expected_rules"])
            exp_lines = set(k["expected_lines"])
            matched_rules = set()
            for r in exp_rules:
                rule_total[r] += 1
                if any(
                    d["rule_id"] == r
                    and (not exp_lines or any(abs(d["line"] - el) <= 1 for el in exp_lines))
                    for d in diags
                ):
                    rule_hits[r] += 1
                    matched_rules.add(r)
            if matched_rules:
                pos_hits += 1
                helpful_cases += 1
            # Co-occurring multi-rule stage metric
            if len(exp_rules) >= 2:
                cooccur_total += 1
                if len(matched_rules) >= 2:
                    cooccur_recovered += 1
                if len(exp_lines) == 1:
                    same_sent_total += 1
                    if len(matched_rules) >= 2:
                        same_sent_second_recovered += 1
            for d in diags:
                if d["rule_id"] not in exp_rules:
                    rule_fp[d["rule_id"]] += 1

    total_usd = sum(v["usd"] for v in run.values())
    mean_lat = statistics.mean(v["latency_s"] for v in run.values())
    return {
        "positive_recall": round(pos_hits / pos_total, 4) if pos_total else 0.0,
        "pos_hits": pos_hits,
        "pos_total": pos_total,
        "control_silence": round(ctrl_silent / ctrl_total, 4) if ctrl_total else 0.0,
        "ctrl_silent": ctrl_silent,
        "ctrl_total": ctrl_total,
        "expert_silence": round(exp_silent / exp_total, 4) if exp_total else 0.0,
        "exp_silent": exp_silent,
        "exp_total": exp_total,
        "helpful_share": round(helpful_cases / emitted_cases, 4) if emitted_cases else 1.0,
        "emitted_cases": emitted_cases,
        "cooccur_both_found": cooccur_recovered,
        "cooccur_total": cooccur_total,
        "same_sent_second_recovered": same_sent_second_recovered,
        "same_sent_total": same_sent_total,
        "per_rule_hits": dict(rule_hits),
        "per_rule_total": dict(rule_total),
        "per_rule_fp": dict(rule_fp),
        "usd": round(total_usd, 6),
        "usd_per_doc": round(total_usd / len(key), 6),
        "mean_latency_s": round(mean_lat, 3),
    }


def score_standalone(run: dict[str, dict[str, Any]], key: dict[str, Any]) -> dict[str, Any]:
    pos_hits = 0
    pos_total = 0
    ctrl_silent = 0
    ctrl_total = 0
    exp_silent = 0
    exp_total = 0
    emitted = 0
    helpful = 0
    for rid, k in key.items():
        line = run[rid]["line"]
        if line > 0:
            emitted += 1
        if k["expect"] == "none":
            if k["category"] == "expert_control":
                exp_total += 1
                if line == 0:
                    exp_silent += 1
            else:
                ctrl_total += 1
                if line == 0:
                    ctrl_silent += 1
        else:
            pos_total += 1
            exp_lines = set(k["expected_lines"])
            if line > 0 and (not exp_lines or any(abs(line - el) <= 1 for el in exp_lines)):
                pos_hits += 1
                helpful += 1
    total_usd = sum(v["usd"] for v in run.values())
    mean_lat = statistics.mean(v["latency_s"] for v in run.values())
    return {
        "positive_recall": round(pos_hits / pos_total, 4) if pos_total else 0.0,
        "pos_hits": pos_hits,
        "pos_total": pos_total,
        "control_silence": round(ctrl_silent / ctrl_total, 4) if ctrl_total else 0.0,
        "ctrl_silent": ctrl_silent,
        "ctrl_total": ctrl_total,
        "expert_silence": round(exp_silent / exp_total, 4) if exp_total else 0.0,
        "exp_silent": exp_silent,
        "exp_total": exp_total,
        "helpful_share": round(helpful / emitted, 4) if emitted else 1.0,
        "emitted_cases": emitted,
        "usd": round(total_usd, 6),
        "usd_per_doc": round(total_usd / len(key), 6),
        "mean_latency_s": round(mean_lat, 3),
    }


def agg_passes(passes: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for field in (
        "positive_recall",
        "control_silence",
        "expert_silence",
        "helpful_share",
        "cooccur_both_found",
        "same_sent_second_recovered",
        "usd",
        "usd_per_doc",
        "mean_latency_s",
    ):
        vals = [p[field] for p in passes]
        out[field] = {
            "mean": round(statistics.mean(vals), 4),
            "sd": round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0,
            "runs": vals,
        }
    # Per-rule mean hits & FPs
    all_r = sorted(
        {r for p in passes for r in (p["per_rule_total"].keys() | p["per_rule_fp"].keys())}
    )
    out["per_rule"] = {}
    for r in all_r:
        tot = passes[0]["per_rule_total"].get(r, 0)
        hits = [p["per_rule_hits"].get(r, 0) for p in passes]
        fps = [p["per_rule_fp"].get(r, 0) for p in passes]
        out["per_rule"][r] = {
            "total": tot,
            "mean_hits": round(statistics.mean(hits), 2),
            "hits_runs": hits,
            "mean_fp": round(statistics.mean(fps), 2),
            "fp_runs": fps,
        }
    return out


def run_golden_d9_diagnostic(mode: str) -> dict[str, Any]:
    """Run live 30 goldens + 12 D9 docs on `stage2_per_rule=mode` into fresh cache."""
    d9_rules = {r: {"enabled": True} for r in ("LOD002", "LOD003", "MIS001", "REF001", "RED001")}
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as cache_tmp:
        prev = os.environ.get("BRAINLINT_CACHE")
        os.environ["BRAINLINT_CACHE"] = cache_tmp
        try:
            # 1. 30 goldens
            cases = sorted((TESTS_ROOT / "golden").glob("*.yaml"))

            def _one_g(cp: Path):
                case = yaml.safe_load(cp.read_text(encoding="utf-8"))
                cfg = load_config(
                    overrides={
                        "lang": case["language"],
                        "decider": "luna",
                        "concepts": case.get("concepts") or {},
                        "personas": case["personas"],
                        "llm": {"backend": "openai", "stage2_per_rule": mode},
                    }
                )
                ext, dec = build_backends(cfg, need_extraction=False)
                res = lint(read_source(str(cp.parent / case["text"]), "markdown"), cfg, ext, dec)
                counts, _ = score_golden(case, res)
                usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
                return counts, usd

            with ThreadPoolExecutor(max_workers=6) as pool:
                g_rows = list(pool.map(_one_g, cases))
            totals: dict[str, Counter] = defaultdict(Counter)
            g_usd = 0.0
            for c, u in g_rows:
                g_usd += u
                for r, ctr in c.items():
                    totals[r].update(ctr)
            g_metrics = {
                r: {
                    "hits": totals[r]["hit"],
                    "misses": totals[r]["miss"],
                    "false_positives": totals[r]["FP"],
                }
                for r in sorted(set(PRIORITY) | totals.keys())
            }
            print(f"[diag:{mode}] goldens done: ${g_usd:.4f}", flush=True)

            # 2. 12 D9 docs
            with tempfile.TemporaryDirectory() as d9_tmp:
                with tarfile.open(REFERENCE / "runtime.tar.gz") as tf:
                    tf.extractall(d9_tmp, filter="data")
                doc_cfgs = sorted((Path(d9_tmp) / "configs").glob("*.yaml"))

                def _one_d9(cp: Path):
                    doc_id = cp.stem
                    ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
                    cfg = load_config(
                        str(cp),
                        overrides={
                            "decider": "luna",
                            "llm": {"backend": "openai", "stage2_per_rule": mode},
                            "rules": d9_rules,
                        },
                    )
                    ext, dec = build_backends(cfg, need_extraction=False)
                    res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg, ext, dec)
                    ws = [d.to_dict() for d in res.diagnostics]
                    matched, _ = measure(ann, ws, [])
                    usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
                    return (
                        doc_id,
                        len(matched["rule_line"]),
                        len(matched["overlap"]),
                        len(ws),
                        usd,
                    )

                with ThreadPoolExecutor(max_workers=4) as pool:
                    d_rows = list(pool.map(_one_d9, doc_cfgs))

            d9_metrics = {
                "exact": sum(x[1] for x in d_rows),
                "overlaps": sum(x[2] for x in d_rows),
                "docs_hit": sum(1 for x in d_rows if x[1] > 0 or x[2] > 0),
                "warnings": sum(x[3] for x in d_rows),
            }
            d9_usd = sum(x[4] for x in d_rows)
            print(f"[diag:{mode}] d9 done: ${d9_usd:.4f} | {d9_metrics}", flush=True)
        finally:
            if prev is None:
                os.environ.pop("BRAINLINT_CACHE", None)
            else:
                os.environ["BRAINLINT_CACHE"] = prev

    return {
        "mode": mode,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "goldens_usd": round(g_usd, 6),
        "d9_usd": round(d9_usd, 6),
        "total_usd": round(g_usd + d9_usd, 6),
        "luna_golden": g_metrics,
        "luna_d9": d9_metrics,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--golden-d9-mode", choices=["verbatim", "lod003_def"], default=None)
    args = parser.parse_args()

    if args.golden_d9_mode:
        diag = run_golden_d9_diagnostic(args.golden_d9_mode)
        (HERE / f"diag-{args.golden_d9_mode}.json").write_text(
            json.dumps(diag, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(diag, indent=2))
        return

    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))
    jobs = load_jobs(panel, key)
    print(f"Loaded {len(jobs)} panel jobs (k={args.k})", flush=True)

    runs: dict[str, Any] = {
        "decide_v7": [],
        "per_rule_verbatim": [],
        "per_rule_lod003_def": [],
    }
    for arm, mode in (
        ("decide_v7", False),
        ("per_rule_verbatim", "verbatim"),
        ("per_rule_lod003_def", "lod003_def"),
    ):
        for pi in range(args.k):
            t0 = time.monotonic()
            r = run_cli_pass(jobs, mode)
            runs[arm].append(r)
            sc = score_cli_pass(r, key)
            print(
                f"[{arm} pass {pi + 1}/{args.k}] recall={sc['positive_recall']:.3f} "
                f"ctrl={sc['control_silence']:.3f} exp={sc['expert_silence']:.3f} "
                f"helpful={sc['helpful_share']:.3f} "
                f"cooccur={sc['cooccur_both_found']}/{sc['cooccur_total']} "
                f"${sc['usd']:.4f} ({time.monotonic() - t0:.1f}s)",
                flush=True,
            )

    client = openai.OpenAI(timeout=60.0, max_retries=2)
    for model_key, model_name in (
        ("standalone_astra", "gpt-6-astra"),
        ("standalone_luna", "gpt-6-luna"),
    ):
        t0 = time.monotonic()
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [
                pool.submit(run_standalone, client, model_name, rid, topic, vname, p)
                for rid, topic, vname, p in jobs
            ]
            runs[model_key] = dict(f.result() for f in futs)
        sc = score_standalone(runs[model_key], key)
        print(
            f"[{model_key}] recall={sc['positive_recall']:.3f} ctrl={sc['control_silence']:.3f} "
            f"exp={sc['expert_silence']:.3f} helpful={sc['helpful_share']:.3f} "
            f"${sc['usd']:.4f} ({time.monotonic() - t0:.1f}s)",
            flush=True,
        )

    summary = {
        arm: agg_passes([score_cli_pass(r, key) for r in runs[arm]])
        for arm in ("decide_v7", "per_rule_verbatim", "per_rule_lod003_def")
    }
    summary["standalone_astra"] = score_standalone(runs["standalone_astra"], key)
    summary["standalone_luna"] = score_standalone(runs["standalone_luna"], key)

    total_usd = (
        sum(
            sum(v["usd"] for v in r.values())
            for arm in ("decide_v7", "per_rule_verbatim", "per_rule_lod003_def")
            for r in runs[arm]
        )
        + summary["standalone_astra"]["usd"]
        + summary["standalone_luna"]["usd"]
    )
    out = {
        "study": "stage2-per-rule",
        "issue": 409,
        "k": args.k,
        "total_usd": round(total_usd, 6),
        "summary": summary,
        "runs": runs,
    }
    (HERE / "sealed-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\nDONE | total_usd=${total_usd:.4f}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
