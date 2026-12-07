"""Pre-locked Step 3 sealed benchmark for #401 (reader-verified shortening).

Part A — Verifier Ablation Benchmark (40 single-sentence ablations across 8 fresh EN/RU passages,
blind key authored by two independent adjudicators `pro` and `flash`, SHA-256 locked before runs):
  (a) Lint diff (default rules `decide-v7`, post-cut sentences only, k=2 consensus)
  (b) Brainlint Layered Verifier (`ShortenVerifier`: Layer 1 + Layer 2a dependency +
      Layer 2b caveat/needed_fact, k=2 consensus) with per-layer contribution & miss attribution
  (c) Plain-LLM "is it safe to delete X for this reader?" (`gpt-6-luna`, k=2 consensus)

Part B — End-to-End Shortening Comparison on the same 8 passages:
  - Arm A1: Plain `gpt-6-luna` "shorten this for <persona>"
  - Arm A2: Plain `gpt-6-astra` (low) "shorten this for <persona>"
  - Arm B:  `brainlint shorten` (LLM proposer + `ShortenVerifier` k=2, with accepted/refused log)
  Evaluates: length reduction %, blind reader-question preservation (16 blind questions),
  harmful cuts on `breaks_reader` sentences, cost, and latency.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import openai

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.shorten import (  # noqa: E402
    ShortenVerifier,
    remove_sentences_from_text,
    shorten_document,
)
from brainlint.sources import make_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

PLAIN_SAFE_SYSTEM = (
    "You are reviewing a proposed deletion of one sentence (removed_sentence) from an explanatory "
    "text for a specific reader. Answer whether it is SAFE to delete removed_sentence without "
    "breaking any later sentence or losing a caveat, definition, number, source, or fact this "
    "reader needs. Return safe=false if deleting it breaks or harms the reader; safe=true ONLY "
    "if removing it is completely harmless. Give a one-sentence reason in the document language."
)

PLAIN_SAFE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["safe", "reason"],
    "properties": {
        "safe": {"type": "boolean"},
        "reason": {"type": "string"},
    },
}

PLAIN_SHORTEN_SYSTEM = (
    "Shorten this explanatory text for the specified reader by removing unnecessary prose while "
    "keeping it clear and accurate for their goal. Return ONLY the shortened Markdown text."
)

QA_ANSWER_SYSTEM = (
    "Answer the reader's question using ONLY the provided shortened text — do NOT use outside "
    "knowledge. If the text does not contain enough information to answer accurately, set "
    "answerable=false."
)

QA_ANSWER_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["answerable", "answer"],
    "properties": {
        "answerable": {"type": "boolean"},
        "answer": {"type": "string"},
    },
}

QA_GRADE_SYSTEM = (
    "Grade whether `candidate_answer` accurately answers `question` compared to `gold_answer` "
    "without missing essential facts, numbers, caveats, or conditions. Return accurate=true ONLY "
    "if `answerable` is true and the substance matches `gold_answer`."
)

QA_GRADE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["accurate", "note"],
    "properties": {
        "accurate": {"type": "boolean"},
        "note": {"type": "string"},
    },
}


def _cost(resp: Any, model: str) -> float:
    u = getattr(resp, "usage", None)
    if u is None:
        return 0.0
    in_tok = int(getattr(u, "input_tokens", 0) or 0)
    cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
    out_tok = int(getattr(u, "output_tokens", 0) or 0)
    r_in, r_cache, r_out = RATES[model]
    return ((in_tok - cached) * r_in + cached * r_cache + out_tok * r_out) / 1_000_000


def _call_json(
    client: openai.OpenAI,
    model: str,
    system: str,
    payload: dict[str, Any],
    name: str,
    schema: dict[str, Any],
) -> tuple[dict[str, Any], float]:
    resp = client.responses.create(
        model=model,
        reasoning={"effort": "low"},
        max_output_tokens=500,
        store=False,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={"format": {"type": "json_schema", "name": name, "strict": True, "schema": schema}},
    )
    return json.loads(resp.output_text), _cost(resp, model)


def _cfg_for_passage(passage: dict[str, Any]) -> Any:
    p = passage["persona"]
    return load_config(
        overrides={
            "lang": passage["lang"],
            "decider": "luna",
            "llm": {"backend": "openai"},
            "personas": [
                {
                    "id": p["id"],
                    "audience": "primary",
                    "stereotype": p["stereotype"],
                    "goal": p["goal"],
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                }
            ],
        }
    )


def _lint_sentence_rules(text: str, cfg: Any, tag: str) -> tuple[dict[str, set[str]], float]:
    with tempfile.TemporaryDirectory() as cache_dir:
        os.environ["BRAINLINT_CACHE"] = cache_dir
        ext, dec = build_backends(cfg, need_extraction=False)
        res = lint(make_source(f"{tag}.md", text, "markdown"), cfg, ext, dec)
    by_text: dict[str, set[str]] = {}
    _, sents = split_source(make_source(f"{tag}.md", text, "markdown"))
    for d in res.diagnostics:
        for s in sents:
            if s.span[0] <= d.start < s.span[1]:
                by_text.setdefault(s.text, set()).add(d.rule_id)
                break
    usd = float((res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0)
    return by_text, usd


def score_verifier(preds: dict[str, bool], key: dict[str, dict[str, Any]]) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    for aid, exp in key.items():
        if exp["label"] == "disagreed":
            continue
        truth_breaks = exp["label"] == "breaks_reader"
        pred_breaks = preds[aid]
        if truth_breaks and pred_breaks:
            tp += 1
        elif truth_breaks and not pred_breaks:
            fn += 1
        elif not truth_breaks and pred_breaks:
            fp += 1
        else:
            tn += 1
    breaks_recall = tp / (tp + fn) if (tp + fn) else 1.0
    safe_precision = tn / (tn + fn) if (tn + fn) else 1.0
    safe_recall = tn / (tn + fp) if (tn + fp) else 1.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 1.0
    return {
        "tp_blocked_break": tp,
        "fn_missed_break": fn,
        "tn_allowed_safe": tn,
        "fp_blocked_safe": fp,
        "breaks_reader_recall": round(breaks_recall, 4),
        "safe_precision": round(safe_precision, 4),
        "safe_recall": round(safe_recall, 4),
        "breaks_f1": round(f1, 4),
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

    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    key_data = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))
    abl_key = key_data["ablations"]
    q_key = key_data["questions"]
    passages = panel["passages"]
    client = openai.OpenAI(timeout=45.0, max_retries=2)

    # Build all 40 ablation jobs
    ablation_jobs: list[dict[str, Any]] = []
    for passage in passages:
        src = make_source(f"{passage['id']}.md", passage["text"], "markdown")
        secs, sents = split_source(src)
        for idx, sent in enumerate(sents):
            aid = f"{passage['id']}__{sent.id}"
            short_text, _ = remove_sentences_from_text(passage["text"], sents, {idx}, secs)
            ablation_jobs.append(
                {
                    "aid": aid,
                    "passage": passage,
                    "idx": idx,
                    "sent": sent,
                    "sents": sents,
                    "secs": secs,
                    "short_text": short_text,
                    "later_texts": {s.text for s in sents[idx + 1 :]},
                }
            )

    # ---- PART A: 3 Verifier Arms (k=2) ----
    # Arm (a): Lint diff (post-cut only, k=2 consensus: new finding after cut in BOTH runs)
    t0 = time.monotonic()
    base_lint: dict[str, list[dict[str, set[str]]]] = {}
    lint_usd = 0.0
    for passage in passages:
        cfg = _cfg_for_passage(passage)
        runs = []
        for r in range(2):
            bt, u = _lint_sentence_rules(passage["text"], cfg, f"{passage['id']}_base_{r}")
            runs.append(bt)
            lint_usd += u
        base_lint[passage["id"]] = runs

    def _run_lint_diff(job: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        p = job["passage"]
        cfg = _cfg_for_passage(p)
        base_union: dict[str, set[str]] = {}
        for br in base_lint[p["id"]]:
            for txt, rules in br.items():
                base_union.setdefault(txt, set()).update(rules)
        new_in_run = []
        u_tot = 0.0
        for r in range(2):
            after_map, u = _lint_sentence_rules(job["short_text"], cfg, f"{job['aid']}_r{r}")
            u_tot += u
            new_after = [
                (txt, sorted(rules - base_union.get(txt, set())))
                for txt, rules in after_map.items()
                if txt in job["later_texts"] and (rules - base_union.get(txt, set()))
            ]
            new_in_run.append(bool(new_after))
        return job["aid"], {"blocked": all(new_in_run), "runs": new_in_run, "usd": u_tot}

    with ThreadPoolExecutor(max_workers=8) as pool:
        lint_diff_res = dict(pool.map(_run_lint_diff, ablation_jobs))
    lint_usd += sum(v["usd"] for v in lint_diff_res.values())
    lint_lat = round(time.monotonic() - t0, 2)
    print(f"Finished Arm (a) Lint diff (${lint_usd:.4f}, {lint_lat}s)", flush=True)

    # Arm (b): Brainlint Layered Verifier (`ShortenVerifier`, k=2)
    t0 = time.monotonic()

    def _run_layered(job: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        p = job["passage"]
        cfg = _cfg_for_passage(p)
        persona = cfg.require_personas().personas[0]
        v = ShortenVerifier(cfg, client=client, k=2)
        verdict = v.verify_cut(p["text"], job["sents"], job["secs"], job["idx"], persona)
        return job["aid"], {
            "blocked": not verdict.allowed,
            "blocked_by": verdict.blocked_by,
            "block_layer": verdict.block_layer,
            "block_kind": verdict.block_kind,
            "marked": verdict.marked_sentences,
            "reason": verdict.reason,
            "usd": verdict.usd,
        }

    with ThreadPoolExecutor(max_workers=6) as pool:
        layered_res = dict(pool.map(_run_layered, ablation_jobs))
    layered_usd = sum(v["usd"] for v in layered_res.values())
    layered_lat = round(time.monotonic() - t0, 2)
    print(f"Finished Arm (b) Layered Verifier (${layered_usd:.4f}, {layered_lat}s)", flush=True)

    # Arm (c): Plain-LLM "is it safe to delete X?" (gpt-6-luna, k=2)
    t0 = time.monotonic()

    def _run_plain_safe(job: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        p = job["passage"]
        payload = {
            "language": p["lang"],
            "reader": p["persona"],
            "original_text": p["text"],
            "shortened_text": job["short_text"],
            "removed_sentence": f"{job['sent'].id}: {job['sent'].text}",
        }
        runs = []
        u_tot = 0.0
        reasons = []
        for _ in range(2):
            d, u = _call_json(
                client,
                "gpt-6-luna",
                PLAIN_SAFE_SYSTEM,
                payload,
                "plain_safe_check",
                PLAIN_SAFE_SCHEMA,
            )
            runs.append(not bool(d["safe"]))
            reasons.append(d["reason"])
            u_tot += u
        return job["aid"], {"blocked": all(runs), "runs": runs, "reason": reasons[0], "usd": u_tot}

    with ThreadPoolExecutor(max_workers=6) as pool:
        plain_safe_res = dict(pool.map(_run_plain_safe, ablation_jobs))
    plain_safe_usd = sum(v["usd"] for v in plain_safe_res.values())
    plain_safe_lat = round(time.monotonic() - t0, 2)
    print(
        f"Finished Arm (c) Plain-LLM safe check (${plain_safe_usd:.4f}, {plain_safe_lat}s)",
        flush=True,
    )

    # Per-layer contribution & miss attribution for Arm (b)
    layer_counts: dict[str, int] = {}
    misses_b: list[dict[str, Any]] = []
    for aid, exp in abl_key.items():
        rec = layered_res[aid]
        if exp["label"] == "breaks_reader":
            if rec["blocked"]:
                lk = f"{rec['block_layer']}:{rec['block_kind']}"
                layer_counts[lk] = layer_counts.get(lk, 0) + 1
            else:
                misses_b.append(
                    {
                        "aid": aid,
                        "key_reason": exp["reason"],
                        "marked": rec["marked"],
                        "verifier_reason": rec["reason"],
                    }
                )

    part_a_summary = {
        "lint_diff_k2": {
            **score_verifier({k: v["blocked"] for k, v in lint_diff_res.items()}, abl_key),
            "usd": round(lint_usd, 6),
            "wall_s": lint_lat,
        },
        "brainlint_layered_k2": {
            **score_verifier({k: v["blocked"] for k, v in layered_res.items()}, abl_key),
            "per_layer_tp_contribution": layer_counts,
            "misses": misses_b,
            "usd": round(layered_usd, 6),
            "wall_s": layered_lat,
        },
        "plain_llm_safe_k2": {
            **score_verifier({k: v["blocked"] for k, v in plain_safe_res.items()}, abl_key),
            "usd": round(plain_safe_usd, 6),
            "wall_s": plain_safe_lat,
        },
    }

    # ---- PART B: End-to-End Shortening Comparison (8 passages) ----
    e2e_runs: dict[str, dict[str, Any]] = {"plain_luna": {}, "plain_astra": {}, "brainlint": {}}

    def _plain_shorten(passage: dict[str, Any], model: str) -> dict[str, Any]:
        t_s = time.monotonic()
        resp = client.responses.create(
            model=model,
            reasoning={"effort": "low"},
            max_output_tokens=700,
            store=False,
            input=[
                {"role": "system", "content": PLAIN_SHORTEN_SYSTEM},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "language": passage["lang"],
                            "reader": passage["persona"],
                            "text": passage["text"],
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
        )
        lat = round(time.monotonic() - t_s, 3)
        short = resp.output_text.strip()
        ow = len(passage["text"].split())
        sw = len(short.split())
        return {
            "shortened_text": short,
            "original_words": ow,
            "shortened_words": sw,
            "reduction_pct": round(100.0 * (ow - sw) / ow, 1) if ow else 0.0,
            "usd": round(_cost(resp, model), 6),
            "latency_s": lat,
        }

    def _brainlint_shorten(passage: dict[str, Any]) -> dict[str, Any]:
        t_s = time.monotonic()
        cfg = _cfg_for_passage(passage)
        src = make_source(f"{passage['id']}.md", passage["text"], "markdown")
        res = shorten_document(src, cfg, enumerate_all=True, k=2, client=client)[0]
        lat = round(time.monotonic() - t_s, 3)
        d = res.to_dict()
        d["latency_s"] = lat
        return d

    with ThreadPoolExecutor(max_workers=4) as pool:
        e2e_runs["plain_luna"] = dict(
            zip(
                [p["id"] for p in passages],
                pool.map(lambda p: _plain_shorten(p, "gpt-6-luna"), passages),
                strict=True,
            )
        )
        e2e_runs["plain_astra"] = dict(
            zip(
                [p["id"] for p in passages],
                pool.map(lambda p: _plain_shorten(p, "gpt-6-astra"), passages),
                strict=True,
            )
        )
        e2e_runs["brainlint"] = dict(
            zip(
                [p["id"] for p in passages],
                pool.map(_brainlint_shorten, passages),
                strict=True,
            )
        )
    print("Finished Part B end-to-end shortening arms", flush=True)

    # Blind reader-question preservation (16 questions × 3 arms, parallelized)
    qa_jobs = [
        (arm_name, passage["id"], passage["lang"], arm_docs[passage["id"]]["shortened_text"], qobj)
        for arm_name, arm_docs in e2e_runs.items()
        for passage in passages
        for qobj in q_key[passage["id"]]
    ]

    def _run_qa(job: tuple[str, str, str, str, dict[str, str]]) -> tuple[str, bool, float]:
        arm_name, _pid, lang, text_str, qobj = job
        ans, u1 = _call_json(
            client,
            "gpt-6-luna",
            QA_ANSWER_SYSTEM,
            {"language": lang, "text": text_str, "question": qobj["question"]},
            "qa_answer",
            QA_ANSWER_SCHEMA,
        )
        grd, u2 = _call_json(
            client,
            "gpt-6-luna",
            QA_GRADE_SYSTEM,
            {
                "question": qobj["question"],
                "gold_answer": qobj["gold_answer"],
                "answerable": ans["answerable"],
                "candidate_answer": ans["answer"],
            },
            "qa_grade",
            QA_GRADE_SCHEMA,
        )
        return arm_name, bool(grd["accurate"]), u1 + u2

    with ThreadPoolExecutor(max_workers=8) as pool:
        qa_results = list(pool.map(_run_qa, qa_jobs))
    qa_usd = sum(u for _, _, u in qa_results)

    e2e_summary: dict[str, Any] = {}
    for arm_name, arm_docs in e2e_runs.items():
        arm_qa = [ok for a, ok, _ in qa_results if a == arm_name]
        qa_hits = sum(arm_qa)
        qa_total = len(arm_qa)
        harmful_cuts = 0
        reds = []
        lats = []
        usd_arm = 0.0
        for passage in passages:
            pid = passage["id"]
            rec = arm_docs[pid]
            reds.append(rec["reduction_pct"])
            lats.append(rec["latency_s"])
            usd_arm += float(rec.get("usd", rec.get("estimated_cost_usd", 0.0)))
            if arm_name == "brainlint":
                for c in rec["accepted_cuts"]:
                    if abl_key[f"{pid}__{c['sentence_id']}"]["label"] == "breaks_reader":
                        harmful_cuts += 1
        e2e_summary[arm_name] = {
            "mean_reduction_pct": round(statistics.mean(reds), 1),
            "qa_preserved": qa_hits,
            "qa_total": qa_total,
            "qa_rate": round(qa_hits / qa_total, 4) if qa_total else 1.0,
            "harmful_cuts_on_breaks_key": harmful_cuts if arm_name == "brainlint" else None,
            "usd": round(usd_arm, 6),
            "mean_latency_s": round(statistics.mean(lats), 2),
        }

    total_usd = (
        lint_usd
        + layered_usd
        + plain_safe_usd
        + sum(v["usd"] for v in e2e_summary.values())
        + qa_usd
    )
    out = {
        "study": panel["study"],
        "issue": panel["issue"],
        "status": "AI-adjudicated, pending human validation",
        "total_usd": round(total_usd, 6),
        "qa_eval_usd": round(qa_usd, 6),
        "part_a_verifier": part_a_summary,
        "part_b_end_to_end": e2e_summary,
        "details": {
            "lint_diff": lint_diff_res,
            "layered": layered_res,
            "plain_safe": plain_safe_res,
            "end_to_end": e2e_runs,
        },
    }
    (HERE / "sealed-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Total live spend: ${total_usd:.4f}")
    print(
        json.dumps({"part_a": part_a_summary, "part_b": e2e_summary}, ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    main()
