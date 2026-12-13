"""Pre-locked sealed benchmark for #426 (comparative brainlint shorten v2).

Part A — Sealed Verifier Ablation Benchmark (48 single-sentence ablations across 6 fresh EN/RU
passages, blind key authored by two independent adjudicators `pro` and `flash`, SHA-256 locked
before any live API calls):
  - Arm A1: Comparative whole-passage verifier (`ShortenVerifier`, k=2, refuse on any NO)
  - Arm A2: Comparative + Layer 1 deterministic pre-filter (`use_layer1_prefilter=True`, k=2)
  Reports overall recall/precision/F1, per-class recall (motivating_question, sequence_step,
  caveat, final_provenance_or_rule), cost, and wall latency.

Part B — End-to-End Shortening at Matched Length (~35-40% word reduction, 6 passages):
  - Arm B1: New `brainlint shorten` (comparative k=2, enumerate_all=True)
  - Arm B2: Plain `gpt-6-luna` shorten (matched target word count = ~62.5% of original)
  - Arm B3: Plain `gpt-6-astra` (low) shorten (matched target word count = ~62.5% of original)
  Measures actual word reduction %, blind Q&A preservation (/18), harmful cuts against the
  locked key (extractive arm), cost, latency, and writes a shuffled, system-blinded
  `audit-pack.json` for blind 6-category auditing (Pilot 2 rubric: term_substitution,
  logic_inversion, modality_shift, unsupported_addition, dropped_caveat, broken_coherence).
"""

from __future__ import annotations

import json
import os
import random
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import openai

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from brainlint.config import load_config  # noqa: E402
from brainlint.shorten import ShortenVerifier, _tokens, shorten_document  # noqa: E402
from brainlint.sources import make_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

PLAIN_SHORTEN_MATCHED_SYSTEM = (
    "Shorten this explanatory Markdown text for the specified reader to approximately the "
    "requested target word count (about 35-40% shorter than the original). Keep all essential "
    "steps, caveats, numbers, and source citations accurate for the reader's goal, and do NOT "
    "add facts, explanations, or claims that are not in the original text. "
    "Return ONLY the shortened Markdown text."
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
    "without missing essential facts, numbers, caveats, conditions, or source citations. "
    "Return accurate=true ONLY if `answerable` is true and the substance matches `gold_answer`."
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


def score_verifier(preds: dict[str, bool], key: dict[str, dict[str, Any]]) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    by_class: dict[str, dict[str, int]] = {}
    for aid, exp in key.items():
        if exp["label"] == "disagreed":
            continue
        cls = exp["class"]
        bucket = by_class.setdefault(cls, {"total": 0, "blocked": 0})
        bucket["total"] += 1
        truth_breaks = exp["label"] == "breaks_reader"
        pred_breaks = preds[aid]
        if pred_breaks:
            bucket["blocked"] += 1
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
        "by_class": by_class,
    }


def _plain_shorten(
    client: openai.OpenAI,
    model: str,
    passage: dict[str, Any],
    target_words: int,
) -> tuple[str, float, float]:
    t0 = time.monotonic()
    p = passage["persona"]
    payload = {
        "language": passage["lang"],
        "reader": {"id": p["id"], "stereotype": p["stereotype"], "goal": p["goal"]},
        "original_words": len(_tokens(passage["text"])),
        "target_words": target_words,
        "text": passage["text"],
    }
    resp = client.responses.create(
        model=model,
        reasoning={"effort": "low"},
        max_output_tokens=800,
        store=False,
        input=[
            {"role": "system", "content": PLAIN_SHORTEN_MATCHED_SYSTEM},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
    )
    elapsed = time.monotonic() - t0
    return resp.output_text.strip() + "\n", _cost(resp, model), elapsed


def _eval_qa(
    client: openai.OpenAI,
    shortened_text: str,
    questions: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], float]:
    usd = 0.0
    rows: list[dict[str, Any]] = []
    for q in questions:
        ans, c1 = _call_json(
            client,
            "gpt-6-luna",
            QA_ANSWER_SYSTEM,
            {"shortened_text": shortened_text, "question": q["question"]},
            "qa_answer",
            QA_ANSWER_SCHEMA,
        )
        usd += c1
        grade, c2 = _call_json(
            client,
            "gpt-6-luna",
            QA_GRADE_SYSTEM,
            {
                "question": q["question"],
                "gold_answer": q["gold_answer"],
                "answerable": ans["answerable"],
                "candidate_answer": ans["answer"],
            },
            "qa_grade",
            QA_GRADE_SCHEMA,
        )
        usd += c2
        rows.append(
            {
                "id": q["id"],
                "answerable": bool(ans["answerable"]),
                "candidate_answer": ans["answer"],
                "accurate": bool(ans["answerable"]) and bool(grade["accurate"]),
                "note": grade["note"],
            }
        )
    return rows, usd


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
    client = openai.OpenAI(timeout=60.0, max_retries=2)

    # Build all 48 ablation jobs
    ablation_jobs: list[dict[str, Any]] = []
    for passage in passages:
        src = make_source(f"{passage['id']}.md", passage["text"], "markdown")
        secs, sents = split_source(src)
        for idx, sent in enumerate(sents):
            ablation_jobs.append(
                {
                    "aid": f"{passage['id']}__{sent.id}",
                    "passage": passage,
                    "idx": idx,
                    "sent": sent,
                    "sents": sents,
                    "secs": secs,
                }
            )

    # ---- PART A: Comparative vs Comparative + Layer 1 pre-filter (k=2) ----
    part_a: dict[str, Any] = {}
    total_usd = 0.0
    for arm_name, use_l1 in [
        ("comparative_k2", False),
        ("comparative_plus_layer1_k2", True),
    ]:
        t0 = time.monotonic()

        def _run_job(job: dict[str, Any], l1: bool = use_l1) -> tuple[str, dict[str, Any]]:
            p = job["passage"]
            cfg = _cfg_for_passage(p)
            persona = cfg.require_personas().personas[0]
            verifier = ShortenVerifier(
                cfg, client=client, k=2, max_workers=2, use_layer1_prefilter=l1
            )
            v = verifier.verify_cut(
                p["text"], job["sents"], job["secs"], job["idx"], persona, lang=p["lang"]
            )
            return job["aid"], {
                "allowed": v.allowed,
                "blocked_by": v.blocked_by,
                "block_layer": v.block_layer,
                "block_kind": v.block_kind,
                "reason": v.reason,
                "marked_sentences": v.marked_sentences,
                "usd": v.usd,
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            res_pairs = list(pool.map(_run_job, ablation_jobs))
        elapsed = time.monotonic() - t0
        details = dict(res_pairs)
        preds = {aid: not d["allowed"] for aid, d in details.items()}
        arm_usd = sum(d["usd"] for d in details.values())
        total_usd += arm_usd
        metrics = score_verifier(preds, abl_key)
        part_a[arm_name] = {
            "metrics": metrics,
            "usd": round(arm_usd, 6),
            "wall_seconds": round(elapsed, 2),
            "details": details,
        }
        print(
            f"[Part A] {arm_name}: recall={metrics['breaks_reader_recall']:.4f}, "
            f"safe_prec={metrics['safe_precision']:.4f}, safe_rec={metrics['safe_recall']:.4f}, "
            f"F1={metrics['breaks_f1']:.4f}, usd=${arm_usd:.4f}, wall={elapsed:.1f}s",
            flush=True,
        )

    # ---- PART B: End-to-End Shortening at Matched Length (~35-40% reduction) ----
    part_b: dict[str, Any] = {
        "brainlint_shorten_comparative": {"docs": []},
        "plain_luna_matched": {"docs": []},
        "plain_astra_matched": {"docs": []},
    }
    qa_usd_total = 0.0
    audit_items: list[dict[str, Any]] = []
    audit_key_map: dict[str, dict[str, str]] = {}
    rng = random.Random(4262026)

    for passage in passages:
        pid = passage["id"]
        orig_words = len(_tokens(passage["text"]))
        # Target 37.5% reduction (midpoint of 35-40%) -> ~62.5% of original words
        target_words = round(orig_words * 0.625)
        cfg = _cfg_for_passage(passage)
        src = make_source(f"{pid}.md", passage["text"], "markdown")
        p_questions = [q for q in q_key if q["passage_id"] == pid]

        # Arm B1: new brainlint shorten (comparative k=2, enumerate_all=True)
        t0 = time.monotonic()
        sr = shorten_document(src, cfg, enumerate_all=True, k=2, client=client)[0]
        b1_lat = time.monotonic() - t0
        harmful_cuts = [
            c.sentence_id
            for c in sr.accepted_cuts
            if abl_key.get(f"{pid}__{c.sentence_id}", {}).get("label") == "breaks_reader"
        ]
        b1_qa, q_u1 = _eval_qa(client, sr.shortened_text, p_questions)
        qa_usd_total += q_u1
        total_usd += sr.usd + q_u1
        part_b["brainlint_shorten_comparative"]["docs"].append(
            {
                "passage_id": pid,
                "original_words": orig_words,
                "shortened_words": sr.shortened_words,
                "reduction_pct": sr.reduction_pct,
                "accepted_ids": [c.sentence_id for c in sr.accepted_cuts],
                "refused_ids": [c.sentence_id for c in sr.refused_cuts],
                "harmful_cuts": harmful_cuts,
                "dropped_headings": sr.dropped_headings,
                "qa": b1_qa,
                "qa_accurate": sum(1 for r in b1_qa if r["accurate"]),
                "usd": sr.usd,
                "latency_s": round(b1_lat, 2),
                "shortened_text": sr.shortened_text,
            }
        )

        # Arm B2: Plain gpt-6-luna shorten (matched length)
        l_text, l_usd, l_lat = _plain_shorten(client, "gpt-6-luna", passage, target_words)
        l_words = len(_tokens(l_text))
        l_red = round(100.0 * (orig_words - l_words) / orig_words, 1)
        b2_qa, q_u2 = _eval_qa(client, l_text, p_questions)
        qa_usd_total += q_u2
        total_usd += l_usd + q_u2
        part_b["plain_luna_matched"]["docs"].append(
            {
                "passage_id": pid,
                "original_words": orig_words,
                "shortened_words": l_words,
                "reduction_pct": l_red,
                "qa": b2_qa,
                "qa_accurate": sum(1 for r in b2_qa if r["accurate"]),
                "usd": round(l_usd, 6),
                "latency_s": round(l_lat, 2),
                "shortened_text": l_text,
            }
        )

        # Arm B3: Plain gpt-6-astra (low) shorten (matched length)
        a_text, a_usd, a_lat = _plain_shorten(client, "gpt-6-astra", passage, target_words)
        a_words = len(_tokens(a_text))
        a_red = round(100.0 * (orig_words - a_words) / orig_words, 1)
        b3_qa, q_u3 = _eval_qa(client, a_text, p_questions)
        qa_usd_total += q_u3
        total_usd += a_usd + q_u3
        part_b["plain_astra_matched"]["docs"].append(
            {
                "passage_id": pid,
                "original_words": orig_words,
                "shortened_words": a_words,
                "reduction_pct": a_red,
                "qa": b3_qa,
                "qa_accurate": sum(1 for r in b3_qa if r["accurate"]),
                "usd": round(a_usd, 6),
                "latency_s": round(a_lat, 2),
                "shortened_text": a_text,
            }
        )

        # Build blinded shuffled audit entries for this passage
        candidates = [
            ("brainlint_shorten_comparative", sr.shortened_text),
            ("plain_luna_matched", l_text),
            ("plain_astra_matched", a_text),
        ]
        rng.shuffle(candidates)
        for label_idx, (arm_id, stext) in enumerate(candidates, start=1):
            blind_id = f"{pid}__cand_{label_idx}"
            audit_key_map[blind_id] = {"passage_id": pid, "arm": arm_id}
            audit_items.append(
                {
                    "id": blind_id,
                    "passage_id": pid,
                    "lang": passage["lang"],
                    "persona": passage["persona"],
                    "original_text": passage["text"],
                    "shortened_text": stext,
                }
            )
        b1_ok = sum(r["accurate"] for r in b1_qa)
        b2_ok = sum(r["accurate"] for r in b2_qa)
        b3_ok = sum(r["accurate"] for r in b3_qa)
        print(
            f"[Part B] {pid}: brainlint=-{sr.reduction_pct}% ({b1_ok}/3, "
            f"harm={len(harmful_cuts)}), luna=-{l_red}% ({b2_ok}/3), "
            f"astra=-{a_red}% ({b3_ok}/3)",
            flush=True,
        )

    for arm_name, arm_data in part_b.items():
        docs = arm_data["docs"]
        arm_data["summary"] = {
            "mean_reduction_pct": round(statistics.mean(d["reduction_pct"] for d in docs), 1),
            "min_reduction_pct": min(d["reduction_pct"] for d in docs),
            "max_reduction_pct": max(d["reduction_pct"] for d in docs),
            "qa_preserved": sum(d["qa_accurate"] for d in docs),
            "qa_total": len(q_key),
            "harmful_cuts_total": (
                sum(len(d["harmful_cuts"]) for d in docs)
                if arm_name == "brainlint_shorten_comparative"
                else None
            ),
            "total_usd": round(sum(d["usd"] for d in docs), 6),
            "mean_latency_s": round(statistics.mean(d["latency_s"] for d in docs), 2),
        }

    out = {
        "study": "issue-426-reader-verified-shortening-v2",
        "part_a": part_a,
        "part_b": part_b,
        "qa_grading_usd": round(qa_usd_total, 6),
        "total_live_usd": round(total_usd, 6),
    }
    (HERE / "sealed-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (HERE / "audit-pack.json").write_text(
        json.dumps({"items": audit_items}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (HERE / "audit-unblind-map.json").write_text(
        json.dumps(audit_key_map, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"DONE! Total live spend: ${total_usd:.4f}", flush=True)


if __name__ == "__main__":
    main()
