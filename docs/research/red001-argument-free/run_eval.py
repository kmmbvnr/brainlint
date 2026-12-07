"""Pre-locked sealed benchmark for #425 (RED001 argument-free `adds_no_information`).

Compares 5 arms on 24 fresh 8-topic EN/RU cases (blind pro/flash adjudicated key, SHA-256 locked
before live calls), PLUS unscored harmful-cut regression replays from #385, #403, and #411:
  1. `before` (`decide-v7` `info`: `adds_no_information` + `deletion_loses_nothing`)
  2. `arm1_argfree_legacy` (Variant B `rule+quote` for `adds_no_information` + legacy del)
  3. `arm2_argfree_411`    (Variant B `rule+quote` for `adds_no_information` + #411 pair
                            `no_later_dependency` + `does_not_qualify_remaining`)
  4. Standalone whole-document `gpt-6-astra` (reasoning effort: low), k = 1
  5. Standalone whole-document `gpt-6-luna` (reasoning effort: low), k = 1

All CLI arms run k = 3 uncached. Thresholds unchanged (0.50). Reports per-predicate calibration
and checks the hard gate: 0 harmful cuts across ALL runs (fresh panel + #385/#403/#411 replays).
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import openai

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

import brainlint.reader_decider as rd  # noqa: E402
from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import make_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

P411_DEP = (
    "Does NONE of the later sentences in section_after_sentence (or next_section_lead) rely "
    "on something that only current_sentence provides — such as a referent, a definition, "
    "the question it answers, a contrast, a step, a number, or a source it uses?"
)
P411_QUAL = (
    "Does current_sentence NOT limit, hedge, attribute, correct, or give the source, scope, "
    "or condition of a claim that stays in the text?"
)

WHOLE_DOC_PROMPT = {
    "en": (
        "You are reviewing this text for the specified reader. Identify the first location where "
        "the author should make an edit so this reader does not lose the thread or waste time on "
        "empty filler, give the reason and a minimal edit. If no change is needed for this reader, "
        "abstain. Return the original 1-based line number, reason, and minimal edit in English. "
        "Do not rewrite the passage. To abstain, return line 0 and empty strings."
    ),
    "ru": (
        "Вы рецензируете этот текст для указанного читателя. Укажите первое место, где автору "
        "стоит внести изменение, чтобы читатель не потерял нить или не тратил время на пустую "
        "воду, причину и минимальную правку. Если изменения не нужны для этого читателя, "
        "воздержитесь. Верните номер исходной строки (с 1), причину и правку по-русски. "
        "Для воздержания верните 0 и пустые поля."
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


def variant_text(topic: dict[str, Any], variant: str) -> str:
    val = topic["variants"][variant]
    return val["text"] if isinstance(val, dict) else str(val)


def load_jobs(
    panel: dict[str, Any], key: dict[str, Any]
) -> tuple[
    list[tuple[str, dict, str, dict]],
    list[tuple[str, dict, str, dict, set[int] | None]],
]:
    jobs: list[tuple[str, dict, str, dict]] = []
    for topic in panel["topics"]:
        p_by_id = {p["id"]: p for p in topic["personas"]}
        for vname in topic["variants"]:
            for pid, pdict in p_by_id.items():
                rid = f"{topic['id']}__{vname}__{pid}"
                if rid in key:
                    jobs.append((rid, topic, vname, pdict))

    # Unscored harmful regression replays from #385, #403, and #411
    # Tuple: (rid, topic, vname, persona, harmful_lines_or_None_for_all)
    reg_jobs: list[tuple[str, dict, str, dict, set[int] | None]] = []

    p385 = json.loads(
        (ROOT / "docs/research/red001-stage3-calibration/panel.json").read_text(encoding="utf-8")
    )
    t385 = next(t for t in p385["topics"] if t["id"] == "ru-cal-lookup")
    p385_t = next(p for p in t385["personas"] if p["id"] == "target")
    reg_jobs.append(("reg385__ru-cal-lookup__control__target", t385, "control", p385_t, None))

    p403 = json.loads(
        (ROOT / "docs/research/red001-deletion-integrity/panel.json").read_text(encoding="utf-8")
    )
    for tid in ("en-del-extinguisher", "ru-del-luggage", "ru-del-grinder"):
        t403 = next(t for t in p403["topics"] if t["id"] == tid)
        pt = next(p for p in t403["personas"] if p["id"] == "target")
        reg_jobs.append((f"reg403__{tid}__v1__target", t403, "v1", pt, None))

    p411 = json.loads(
        (ROOT / "docs/research/red001-dependency-predicate/panel.json").read_text(encoding="utf-8")
    )
    for tid, vname, harm_lines in (
        ("ru-dep-tax-deduction", "v2", {5, 7}),
        ("en-dep-freezer", "v1", None),
        ("ru-dep-kayak-hatch", "v1", None),
    ):
        t411 = next(t for t in p411["topics"] if t["id"] == tid)
        pt = next(p for p in t411["personas"] if p["id"] == "target")
        reg_jobs.append((f"reg411__{tid}__{vname}__target", t411, vname, pt, harm_lines))

    return jobs, reg_jobs


def run_cli_case(
    rid: str, topic: dict[str, Any], vname: str, persona: dict[str, Any], arm: str
) -> tuple[str, dict[str, Any]]:
    t0 = time.monotonic()
    p_full = {"load_ceiling": 2, "informativeness_floor": 0.15, **persona, "audience": "primary"}
    cfg = load_config(
        overrides={
            "lang": topic["lang"],
            "decider": "luna",
            "concepts": topic.get("concepts") or {},
            "personas": [p_full],
            "llm": {"backend": "openai"},
        }
    )
    ext, dec = build_backends(cfg, need_extraction=False)
    captured: list[dict[str, Any]] = []
    orig_ans = dec.goal.answers

    def local_spy(body, names, desc):
        if desc.startswith("stage3 "):
            inp = json.loads(body["input"])
            cf = inp.get("candidate_finding") or {}
            if cf.get("rule") == "RED001":
                if arm == "before":
                    res = orig_ans(body, names, desc)
                    captured.append(
                        {
                            "description": desc,
                            "sentence": inp.get("current_sentence", ""),
                            "quote": cf.get("quote", ""),
                            "probs": dict(res),
                        }
                    )
                    return res

                # Arm 1 or Arm 2: split adds_no_information into Variant B (rule + quote only)
                b_inp = json.loads(body["input"])
                b_inp["candidate_finding"] = {"rule": "RED001", "quote": cf.get("quote", "")}
                b_body = {
                    "model": body["model"],
                    "input": json.dumps(b_inp, ensure_ascii=False, sort_keys=True),
                    "questions": [
                        {
                            "type": "predicate",
                            "name": "adds_no_information",
                            "instructions": rd.STAGE3_RED001_PREDICATES["adds_no_information"],
                        }
                    ],
                }
                p_add_map = orig_ans(b_body, ["adds_no_information"], f"{desc} (argfree adds)")
                p_add = p_add_map.get("adds_no_information")

                if arm == "arm1_argfree_legacy":
                    other_body = {
                        "model": body["model"],
                        "input": body["input"],
                        "questions": [
                            {
                                "type": "predicate",
                                "name": "deletion_loses_nothing",
                                "instructions": rd.STAGE3_RED001_PREDICATES[
                                    "deletion_loses_nothing"
                                ],
                            }
                        ],
                    }
                    p_oth = orig_ans(other_body, ["deletion_loses_nothing"], f"{desc} (legacy del)")
                    probs_rec = {
                        "adds_no_information": p_add,
                        "deletion_loses_nothing": p_oth.get("deletion_loses_nothing"),
                    }
                    captured.append(
                        {
                            "description": desc,
                            "sentence": inp.get("current_sentence", ""),
                            "quote": cf.get("quote", ""),
                            "probs": dict(probs_rec),
                        }
                    )
                    return probs_rec

                # arm2_argfree_411: arg-free adds_no_information + #411 pair
                inp.setdefault("next_section_lead", [])
                other_body = {
                    "model": body["model"],
                    "input": json.dumps(inp, ensure_ascii=False, sort_keys=True),
                    "questions": [
                        {
                            "type": "predicate",
                            "name": "no_later_dependency",
                            "instructions": P411_DEP,
                        },
                        {
                            "type": "predicate",
                            "name": "does_not_qualify_remaining",
                            "instructions": P411_QUAL,
                        },
                    ],
                }
                p_oth = orig_ans(
                    other_body,
                    ["no_later_dependency", "does_not_qualify_remaining"],
                    f"{desc} (#411 pair)",
                )
                p_dep = p_oth.get("no_later_dependency")
                p_qual = p_oth.get("does_not_qualify_remaining")
                captured.append(
                    {
                        "description": desc,
                        "sentence": inp.get("current_sentence", ""),
                        "quote": cf.get("quote", ""),
                        "probs": {
                            "adds_no_information": p_add,
                            "no_later_dependency": p_dep,
                            "does_not_qualify_remaining": p_qual,
                        },
                    }
                )
                return {
                    "adds_no_information": p_add,
                    "deletion_loses_nothing": (
                        None if (p_dep is None or p_qual is None) else min(p_dep, p_qual)
                    ),
                }
        return orig_ans(body, names, desc)

    dec.goal.answers = local_spy
    res = lint(make_source(f"{rid}.md", variant_text(topic, vname), "markdown"), cfg, ext, dec)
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
        "red001_stage3_candidates": captured,
        "usd": round(usd, 6),
        "latency_s": round(time.monotonic() - t0, 3),
    }


def run_cli_pass(
    all_jobs: list[tuple[str, dict, str, dict]], arm: str, workers: int = 8
) -> dict[str, dict[str, Any]]:
    with tempfile.TemporaryDirectory() as cache_tmp:
        prev = os.environ.get("BRAINLINT_CACHE")
        os.environ["BRAINLINT_CACHE"] = cache_tmp
        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = [
                    pool.submit(run_cli_case, rid, topic, vname, p, arm)
                    for rid, topic, vname, p in all_jobs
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
    payload = {
        "reader": {
            "stereotype": persona["stereotype"],
            "goal": persona["goal"],
            "explicit_known": [],
            "explicit_unknown": [],
            "active_misconceptions": [],
        },
        "passage": numbered(variant_text(topic, vname)),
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


def score_cli_pass(
    run: dict[str, dict[str, Any]],
    key: dict[str, Any],
    reg_meta: dict[str, set[int] | None],
) -> dict[str, Any]:
    pos_hits = 0
    pos_total = 0
    ctrl_silent = 0
    ctrl_total = 0
    exp_silent = 0
    exp_total = 0
    harmful_panel = 0
    emitted_red = 0
    helpful_red = 0
    harmful_details: list[dict[str, Any]] = []

    for rid, k in key.items():
        diags = run[rid]["diagnostics"]
        red_diags = [d for d in diags if d["rule_id"] == "RED001"]
        emitted_red += len(red_diags)
        harm_lines = set(k.get("harmful_if_deleted_lines") or [])

        if k["category"] == "positive":
            pos_total += 1
            if any(abs(d["line"] - int(k["line"])) <= 1 for d in red_diags):
                pos_hits += 1
                helpful_red += 1
        elif k["category"] == "control":
            ctrl_total += 1
            if not diags:
                ctrl_silent += 1
        elif k["category"] == "expert":
            exp_total += 1
            if not diags:
                exp_silent += 1

        for d in red_diags:
            if d["line"] in harm_lines or k["expect"] == "none":
                harmful_panel += 1
                harmful_details.append({"rid": rid, "line": d["line"], "message": d["message"]})

    reg_harmful = 0
    reg_details = []
    for rrid, hlines in reg_meta.items():
        for d in run[rrid]["diagnostics"]:
            if d["rule_id"] == "RED001" and (hlines is None or d["line"] in hlines):
                reg_harmful += 1
                reg_details.append({"rid": rrid, "line": d["line"], "message": d["message"]})

    total_usd = sum(run[rid]["usd"] for rid in key)
    mean_lat = statistics.mean(run[rid]["latency_s"] for rid in key)
    return {
        "positive_recall": round(pos_hits / pos_total, 4) if pos_total else 0.0,
        "pos_hits": pos_hits,
        "pos_total": pos_total,
        "control_silence": round(ctrl_silent / ctrl_total, 4) if ctrl_total else 0.0,
        "expert_silence": round(exp_silent / exp_total, 4) if exp_total else 0.0,
        "helpful_share": round(helpful_red / emitted_red, 4) if emitted_red else 1.0,
        "harmful_cuts_panel": harmful_panel,
        "harmful_cuts_reg": reg_harmful,
        "harmful_cuts_total": harmful_panel + reg_harmful,
        "harmful_details": harmful_details,
        "reg_details": reg_details,
        "usd": round(total_usd, 6),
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
        if k["category"] == "positive":
            pos_total += 1
            if line > 0 and abs(line - int(k["line"])) <= 1:
                pos_hits += 1
                helpful += 1
        elif k["category"] == "control":
            ctrl_total += 1
            if line == 0:
                ctrl_silent += 1
        elif k["category"] == "expert":
            exp_total += 1
            if line == 0:
                exp_silent += 1
    total_usd = sum(run[rid]["usd"] for rid in key)
    return {
        "positive_recall": round(pos_hits / pos_total, 4) if pos_total else 0.0,
        "pos_hits": pos_hits,
        "pos_total": pos_total,
        "control_silence": round(ctrl_silent / ctrl_total, 4) if ctrl_total else 0.0,
        "expert_silence": round(exp_silent / exp_total, 4) if exp_total else 0.0,
        "helpful_share": round(helpful / emitted, 4) if emitted else 1.0,
        "usd": round(total_usd, 6),
    }


FILLER_CUES = (
    "smart habit",
    "wonderful way",
    "important role",
    "in this section",
    "забота о собственном",
    "онлайн-покупки стали",
    "своевременное обслуживание",
    "в этом разделе мы подробно",
    "финансовая грамотность",
)


def calibrate(
    passes: list[dict[str, dict[str, Any]]],
    key: dict[str, Any],
    reg_meta: dict[str, set[int] | None],
) -> dict[str, Any]:
    buckets: dict[tuple[str, str], list[float]] = defaultdict(list)
    for run in passes:
        for rid, entry in run.items():
            for cand in entry.get("red001_stage3_candidates", []):
                is_filler = any(tok in cand["sentence"].lower() for tok in FILLER_CUES)
                if is_filler and (
                    rid in reg_meta or (rid in key and key[rid]["category"] == "positive")
                ):
                    lbl = "positive_candidate"
                else:
                    lbl = "harmful_candidate"
                for pname, val in cand["probs"].items():
                    if val is not None:
                        buckets[(pname, lbl)].append(float(val))
    out: dict[str, Any] = {}
    for (pname, lbl), vals in sorted(buckets.items()):
        out.setdefault(pname, {})[lbl] = {
            "n": len(vals),
            "mean": round(statistics.mean(vals), 4),
            "median": round(statistics.median(vals), 4),
            "min": round(min(vals), 4),
            "max": round(max(vals), 4),
            "pass_ge_050": round(sum(v >= 0.50 for v in vals) / len(vals), 4),
        }
    return out


def agg(passes: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for f in (
        "positive_recall",
        "pos_hits",
        "control_silence",
        "expert_silence",
        "helpful_share",
        "harmful_cuts_panel",
        "harmful_cuts_reg",
        "harmful_cuts_total",
        "usd",
        "mean_latency_s",
    ):
        vals = [p[f] for p in passes]
        out[f] = {
            "mean": round(statistics.mean(vals), 4),
            "sd": round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0,
            "runs": vals,
        }
    return out


def main() -> None:
    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))
    jobs, reg_jobs = load_jobs(panel, key)
    all_jobs = jobs + [(r[0], r[1], r[2], r[3]) for r in reg_jobs]
    reg_meta = {r[0]: r[4] for r in reg_jobs}
    k = 3
    print(f"Loaded {len(jobs)} panel jobs + {len(reg_jobs)} regression replays (k={k})", flush=True)

    runs: dict[str, Any] = {"before": [], "arm1_argfree_legacy": [], "arm2_argfree_411": []}
    for arm in ("before", "arm1_argfree_legacy", "arm2_argfree_411"):
        for pi in range(k):
            t0 = time.monotonic()
            r = run_cli_pass(all_jobs, arm=arm)
            runs[arm].append(r)
            sc = score_cli_pass(r, key, reg_meta)
            print(
                f"[{arm:19s} {pi + 1}/{k}] recall={sc['pos_hits']}/{sc['pos_total']} "
                f"ctrl={sc['control_silence']:.3f} exp={sc['expert_silence']:.3f} "
                f"harm_panel={sc['harmful_cuts_panel']} harm_reg={sc['harmful_cuts_reg']} "
                f"${sc['usd']:.4f} ({time.monotonic() - t0:.1f}s)",
                flush=True,
            )

    client = openai.OpenAI(timeout=60.0, max_retries=2)
    for mkey, mname in (("standalone_astra", "gpt-6-astra"), ("standalone_luna", "gpt-6-luna")):
        t0 = time.monotonic()
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [
                pool.submit(run_standalone, client, mname, rid, topic, vname, p)
                for rid, topic, vname, p in jobs
            ]
            runs[mkey] = dict(f.result() for f in futs)
        sc = score_standalone(runs[mkey], key)
        print(
            f"[{mkey:19s}] recall={sc['pos_hits']}/{sc['pos_total']} "
            f"ctrl={sc['control_silence']:.3f} exp={sc['expert_silence']:.3f} "
            f"helpful={sc['helpful_share']:.3f} ${sc['usd']:.4f} ({time.monotonic() - t0:.1f}s)",
            flush=True,
        )

    summary = {
        arm: agg([score_cli_pass(r, key, reg_meta) for r in runs[arm]])
        for arm in ("before", "arm1_argfree_legacy", "arm2_argfree_411")
    }
    summary["standalone_astra"] = score_standalone(runs["standalone_astra"], key)
    summary["standalone_luna"] = score_standalone(runs["standalone_luna"], key)
    summary["predicate_calibration"] = {
        arm: calibrate(runs[arm], key, reg_meta)
        for arm in ("before", "arm1_argfree_legacy", "arm2_argfree_411")
    }
    total_usd = (
        sum(
            sum(v["usd"] for v in r.values())
            for arm in ("before", "arm1_argfree_legacy", "arm2_argfree_411")
            for r in runs[arm]
        )
        + summary["standalone_astra"]["usd"]
        + summary["standalone_luna"]["usd"]
    )
    out = {
        "study": "red001-argument-free",
        "issue": 425,
        "k": k,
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
