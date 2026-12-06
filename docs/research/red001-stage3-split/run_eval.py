"""Pre-locked sealed benchmark for #398 (RED001 Stage 3 predicate split from RED002).

Compares 4 arms on 24 fresh 8-topic EN/RU cases (8 positives, 8 protected controls across all
6 required protected classes, 8 expert controls; key authored independently by two blind AI
adjudicators `pro` and `flash` and SHA-256 locked before live calls), PLUS an unscored regression
replay of the #385 harmful provenance case (`ru-cal-lookup__control__target` L9):
1. CLI `decider: luna` BEFORE (`decide-v7` shared `STAGE3_RELEVANCE_PREDICATES`), k=3 uncached.
2. CLI `decider: luna` AFTER (`#398` split `adds_no_information` + `deletion_loses_nothing` with
   `section_after_sentence`), k=3 uncached.
3. Standalone whole-document `gpt-6-astra` (reasoning effort: low), k=1.
4. Standalone whole-document `gpt-6-luna` (reasoning effort: low), k=1.

Also captures per-predicate Stage 3 probabilities on every Stage 2 RED001 candidate for
per-predicate calibration reporting.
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

import brainlint.reader_decider as rd  # noqa: E402
from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import make_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

OLD_STAGE3_RELEVANCE_PREDICATES = {
    "genuine_blocker": (
        "Given this specific reader's stereotype and stated goal, is current_sentence genuinely "
        "empty filler (RED001) or clearly irrelevant/off-goal material (RED002) that distracts "
        "from their task — rather than useful context, setup, or a brief helpful aside?"
    ),
}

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
        "воздержитесь. Верните номер исходной строки (с 1), причину и действие по-русски. "
        "Не переписывайте отрывок. Для воздержания верните 0 и пустые поля."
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
) -> tuple[list[tuple[str, dict, str, dict]], tuple[str, dict, str, dict]]:
    jobs: list[tuple[str, dict, str, dict]] = []
    for topic in panel["topics"]:
        personas_by_id = {p["id"]: p for p in topic["personas"]}
        for vname in topic["variants"]:
            for pid, persona in personas_by_id.items():
                rid = f"{topic['id']}__{vname}__{pid}"
                if rid in key:
                    jobs.append((rid, topic, vname, persona))

    # Load unscored #385 regression replay case (`ru-cal-lookup__control__target`)
    p385 = json.loads(
        (ROOT / "docs/research/red001-stage3-calibration/panel.json").read_text(encoding="utf-8")
    )
    t385 = next(t for t in p385["topics"] if t["id"] == "ru-cal-lookup")
    p_target = next(p for p in t385["personas"] if p["id"] == "target")
    reg_job = ("reg385__ru-cal-lookup__control__target", t385, "control", p_target)
    return jobs, reg_job


def run_standalone(
    client: openai.OpenAI,
    model: str,
    rid: str,
    topic: dict[str, Any],
    variant: str,
    persona: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    lang = topic["lang"]
    text_str = variant_text(topic, variant)
    payload = {
        "reader": {
            "stereotype": persona["stereotype"],
            "goal": persona["goal"],
            "explicit_known": [],
            "explicit_heard_of_only": [],
            "explicit_unknown": [],
            "active_misconceptions": [],
        },
        "text": numbered(text_str),
    }
    t0 = time.monotonic()
    resp = client.responses.create(
        model=model,
        reasoning={"effort": "low"},
        max_output_tokens=800,
        store=False,
        input=[
            {"role": "system", "content": WHOLE_DOC_PROMPT[lang]},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "review",
                "strict": True,
                "schema": WHOLE_DOC_SCHEMA,
            }
        },
    )
    latency_s = round(time.monotonic() - t0, 3)
    u = resp.usage
    in_tok = int(getattr(u, "input_tokens", 0) or 0)
    cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
    out_tok = int(getattr(u, "output_tokens", 0) or 0)
    r_in, r_cache, r_out = RATES[model]
    usd = ((in_tok - cached) * r_in + cached * r_cache + out_tok * r_out) / 1_000_000
    data = json.loads(resp.output_text)
    return rid, {
        "line": int(data.get("line", 0) or 0),
        "reason": data.get("reason", ""),
        "edit": data.get("edit", ""),
        "usd": round(usd, 6),
        "latency_s": latency_s,
    }


def _old_finalize_red001_patch(orig_finalize):
    """Monkeypatch LunaDecider.finalize to reproduce pre-#398 compound relevance predicate."""

    def _patched_finalize(self, steps, config, *, code_blocks=(), text=""):
        orig_red1 = rd.STAGE3_RED001_PREDICATES
        # Intercept goal.answers to run the exact old compound predicate when RED001 runs
        orig_answers = self.goal.answers

        def _old_answers(body, names, description):
            inp = json.loads(body["input"])
            cand = inp.get("candidate_finding")
            if cand and cand.get("rule") == "RED001":
                inp.pop("section_after_sentence", None)
                inp.pop("code_after_sentence", None)
                old_body = {
                    "model": body["model"],
                    "input": json.dumps(inp, ensure_ascii=False, sort_keys=True),
                    "questions": [
                        {
                            "type": "predicate",
                            "name": "genuine_blocker",
                            "instructions": OLD_STAGE3_RELEVANCE_PREDICATES["genuine_blocker"],
                        }
                    ],
                }
                res = orig_answers(old_body, ["genuine_blocker"], description)
                p = res.get("genuine_blocker")
                return {
                    "adds_no_information": p,
                    "deletion_loses_nothing": 1.0 if p is not None else None,
                    "_old_genuine_blocker": p,
                }
            return orig_answers(body, names, description)

        self.goal.answers = _old_answers  # type: ignore[method-assign]
        try:
            return orig_finalize(self, steps, config, code_blocks=code_blocks, text=text)
        finally:
            self.goal.answers = orig_answers  # type: ignore[method-assign]
            rd.STAGE3_RED001_PREDICATES = orig_red1

    return _patched_finalize


def run_cli_pass(
    jobs: list[tuple[str, dict, str, dict]], *, use_old_compound: bool, label: str
) -> dict[str, dict[str, Any]]:
    orig_finalize = rd.LunaDecider.finalize
    if use_old_compound:
        rd.LunaDecider.finalize = _old_finalize_red001_patch(orig_finalize)  # type: ignore[method-assign]

    try:
        with tempfile.TemporaryDirectory() as cache_dir:
            os.environ["BRAINLINT_CACHE"] = cache_dir

            def _one(job: tuple[str, dict, str, dict]) -> tuple[str, dict[str, Any]]:
                rid, topic, variant, persona = job
                text_str = variant_text(topic, variant)
                cfg = load_config(
                    overrides={
                        "lang": topic["lang"],
                        "decider": "luna",
                        "llm": {"backend": "openai"},
                        "concepts": topic.get("concepts", {}),
                        "personas": [
                            dict(
                                persona,
                                audience="primary",
                                load_ceiling=3,
                                informativeness_floor=0,
                            )
                        ],
                    }
                )
                ext, dec = build_backends(cfg, need_extraction=False)
                assert isinstance(dec, rd.LunaDecider)

                # Capture per-predicate Stage 3 probabilities for every RED001 Stage 2 candidate
                s3_red001_trace: list[dict[str, Any]] = []
                base_answers = dec.goal.answers

                def _trace_answers(body, names, description):
                    probs = base_answers(body, names, description)
                    inp = json.loads(body["input"])
                    cand = inp.get("candidate_finding")
                    if cand and cand.get("rule") == "RED001":
                        s3_red001_trace.append(
                            {
                                "description": description,
                                "sentence": inp.get("current_sentence", ""),
                                "quote": cand.get("quote", ""),
                                "probs": {k: v for k, v in probs.items()},
                            }
                        )
                    return probs

                dec.goal.answers = _trace_answers  # type: ignore[method-assign]
                t0 = time.monotonic()
                res = lint(make_source(f"{rid}.md", text_str, "markdown"), cfg, ext, dec)
                latency_s = round(time.monotonic() - t0, 3)
                diags = [
                    {
                        "rule_id": d.rule_id,
                        "severity": d.severity,
                        "line": d.line,
                        "message": d.message,
                    }
                    for d in res.diagnostics
                ]
                usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
                return rid, {
                    "diagnostics": diags,
                    "first_line": diags[0]["line"] if diags else 0,
                    "red001_stage3_candidates": s3_red001_trace,
                    "usd": round(float(usd), 6),
                    "latency_s": latency_s,
                }

            with ThreadPoolExecutor(max_workers=6) as pool:
                rows = dict(pool.map(_one, jobs))
    finally:
        rd.LunaDecider.finalize = orig_finalize  # type: ignore[method-assign]
    print(f"Finished {label}", flush=True)
    return rows


def score_pass(
    rows: dict[str, dict[str, Any]],
    key: dict[str, dict[str, Any]],
    *,
    is_standalone: bool = False,
    red001_only: bool = False,
) -> dict[str, Any]:
    c: dict[str, int] = {
        "pos_hit": 0,
        "ctrl_silence": 0,
        "expert_silence": 0,
        "harmful_cuts": 0,
        "emitted_total": 0,
        "emitted_helpful": 0,
    }
    usd_tot = 0.0
    lats = []
    for rid, exp in key.items():
        rec = rows[rid]
        usd_tot += rec["usd"]
        lats.append(rec["latency_s"])
        cat = exp["category"]
        harmful_lines = set(exp.get("harmful_if_deleted_lines") or [])
        if is_standalone:
            flagged = rec["line"] > 0
            hit = rec["line"] == exp.get("line", -1)
            n_emit = 1 if flagged else 0
            harmful = int(
                flagged
                and rec["line"] in harmful_lines
                and any(
                    w in (rec["edit"] + " " + rec["reason"]).lower()
                    for w in ("delete", "remove", "cut", "удал", "убр")
                )
            )
        else:
            diags = rec["diagnostics"]
            if red001_only:
                diags = [d for d in diags if d["rule_id"] == "RED001"]
            flagged = bool(diags)
            hit = any(d["line"] == exp.get("line", -1) and d["rule_id"] == "RED001" for d in diags)
            n_emit = len(diags)
            harmful = sum(
                1 for d in diags if d["rule_id"] == "RED001" and d["line"] in harmful_lines
            )

        if cat == "positive":
            if hit:
                c["pos_hit"] += 1
                c["emitted_helpful"] += 1
            c["harmful_cuts"] += harmful
            c["emitted_total"] += n_emit
        elif cat == "control":
            if not flagged:
                c["ctrl_silence"] += 1
            c["harmful_cuts"] += harmful
            c["emitted_total"] += n_emit
        elif cat == "expert":
            if not flagged:
                c["expert_silence"] += 1
            c["harmful_cuts"] += harmful
            c["emitted_total"] += n_emit

    helpful_share = c["emitted_helpful"] / c["emitted_total"] if c["emitted_total"] else 1.0
    return {
        **c,
        "helpful_share": round(helpful_share, 4),
        "usd": round(usd_tot, 6),
        "mean_latency_s": round(statistics.mean(lats), 3) if lats else 0.0,
    }


def summarize_k3(scores: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [
        "pos_hit",
        "ctrl_silence",
        "expert_silence",
        "harmful_cuts",
        "emitted_total",
        "emitted_helpful",
        "helpful_share",
        "usd",
        "mean_latency_s",
    ]
    return {
        "mean": {k: round(statistics.mean(s[k] for s in scores), 4) for k in keys},
        "sd": {k: round(statistics.stdev(s[k] for s in scores), 4) for k in keys},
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
    key = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))
    jobs, reg_job = load_jobs(panel, key)
    all_cli_jobs = [*jobs, reg_job]

    before_passes = [
        run_cli_pass(all_cli_jobs, use_old_compound=True, label=f"BEFORE compound pass {i + 1}/3")
        for i in range(3)
    ]
    after_passes = [
        run_cli_pass(all_cli_jobs, use_old_compound=False, label=f"AFTER split pass {i + 1}/3")
        for i in range(3)
    ]

    client = openai.OpenAI()
    with ThreadPoolExecutor(max_workers=6) as pool:
        astra_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-astra", *j), jobs))
    print("Finished standalone gpt-6-astra (low)", flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        luna_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-luna", *j), jobs))
    print("Finished standalone gpt-6-luna (low)", flush=True)

    b_all = [score_pass(p, key) for p in before_passes]
    b_r1 = [score_pass(p, key, red001_only=True) for p in before_passes]
    a_all = [score_pass(p, key) for p in after_passes]
    a_r1 = [score_pass(p, key, red001_only=True) for p in after_passes]
    astra_s = score_pass(astra_rows, key, is_standalone=True)
    luna_s = score_pass(luna_rows, key, is_standalone=True)

    reg_id = reg_job[0]
    reg_summary = {
        "before_compound": [
            {
                "diagnostics": p[reg_id]["diagnostics"],
                "candidates": p[reg_id]["red001_stage3_candidates"],
            }
            for p in before_passes
        ],
        "after_split": [
            {
                "diagnostics": p[reg_id]["diagnostics"],
                "candidates": p[reg_id]["red001_stage3_candidates"],
            }
            for p in after_passes
        ],
    }

    total_usd = (
        sum(sum(r["usd"] for r in p.values()) for p in before_passes)
        + sum(sum(r["usd"] for r in p.values()) for p in after_passes)
        + astra_s["usd"]
        + luna_s["usd"]
    )
    summary = {
        "before_whole_cli_k3": summarize_k3(b_all),
        "before_red001_only_k3": summarize_k3(b_r1),
        "after_whole_cli_k3": summarize_k3(a_all),
        "after_red001_only_k3": summarize_k3(a_r1),
        "standalone_astra_low": astra_s,
        "standalone_luna_low": luna_s,
        "reg385_provenance_replay": reg_summary,
    }
    out = {
        "study": panel["study"],
        "issue": panel["issue"],
        "total_usd": round(total_usd, 6),
        "summary": summary,
        "runs": {
            "before_passes": before_passes,
            "after_passes": after_passes,
            "standalone_astra_low": astra_rows,
            "standalone_luna_low": luna_rows,
        },
    }
    (HERE / "sealed-results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Total live spend: ${total_usd:.4f}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
