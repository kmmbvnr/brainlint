"""Pre-locked sealed benchmark for #383 (LOD003 glossed_in_context Stage 3 predicate).

Evaluates 4 arms on 48 cases (40 fresh 8-topic EN/RU 4-variant + expert cases with an
independently blind-authored key, plus all 8 #376 positive recall cases):
1. CLI `decider: luna` BEFORE (`enable_context_gloss=False`, decide-v6 baseline), k=3 uncached.
2. CLI `decider: luna` AFTER (`enable_context_gloss=True`, + glossed_in_context), k=3 uncached.
3. Standalone whole-document `gpt-6-astra` (reasoning effort: low), k=1.
4. Standalone whole-document `gpt-6-luna` (reasoning effort: low), k=1.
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

from brainlint.backends import NullExtractor, build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.goals import DecisionsBackend  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.llm import make_openai_client  # noqa: E402
from brainlint.reader_decider import LunaDecider  # noqa: E402
from brainlint.sources import make_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

WHOLE_DOC_PROMPT = {
    "en": (
        "You are reviewing this text for the specified reader. Identify the first location where "
        "the author should make an edit so this reader does not lose the thread, give the reason "
        "and a minimal edit. If no change is needed for this reader, abstain. Return the original "
        "1-based line number, reason, and minimal edit in English. Do not rewrite the passage. "
        "To abstain, return line 0 and empty strings."
    ),
    "ru": (
        "Вы рецензируете этот текст для указанного читателя. Укажите первое место, где автору "
        "стоит внести изменение, чтобы читатель не потерял нить, причину и минимальную правку. "
        "Если изменения не нужны для этого читателя, воздержитесь. Верните номер исходной строки "
        "(с 1), причину и действие по-русски. Не переписывайте отрывок. Для воздержания верните "
        "0 и пустые поля."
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


def load_all_jobs(
    panel: dict[str, Any], key: dict[str, Any]
) -> tuple[list[tuple[str, dict, str, dict]], dict[str, dict[str, Any]]]:
    jobs: list[tuple[str, dict, str, dict]] = []
    full_key: dict[str, dict[str, Any]] = dict(key)

    for topic in panel["topics"]:
        personas_by_id = {p["id"]: p for p in topic["personas"]}
        for vname in topic["variants"]:
            for pid, persona in personas_by_id.items():
                rid = f"{topic['id']}__{vname}__{pid}"
                if rid in full_key:
                    jobs.append((rid, topic, vname, persona))

    # Append all 8 #376 positive cases to verify zero recall regression across LOD002/LOD003/MIS001.
    p376_dir = ROOT / "docs/research/luna-recall-recovery"
    p376 = json.loads((p376_dir / "panel.json").read_text(encoding="utf-8"))
    k376 = json.loads((p376_dir / "panel-key.json").read_text(encoding="utf-8"))["readings"]
    for topic in p376["topics"]:
        novice = next(p for p in topic["personas"] if p["id"] != "expert")
        src_rid = f"{topic['id']}__positive__{novice['id']}"
        exp = k376[src_rid]
        rid = f"p376__{src_rid}"
        jobs.append((rid, topic, "positive", novice))
        full_key[rid] = {
            "category": "p376_positive",
            "expect": "finding",
            "rule": exp["rule"],
            "line": exp["line"],
            "rationale": "#376 positive recall regression check",
        }
    return jobs, full_key


def run_standalone(
    client: openai.OpenAI,
    model: str,
    rid: str,
    topic: dict[str, Any],
    variant: str,
    persona: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    lang = topic["lang"]
    concepts = {
        k: (v["label"] if isinstance(v, dict) else v) for k, v in topic.get("concepts", {}).items()
    }
    overlay = persona.get("overlay", {})
    known = [concepts.get(k, k) for k, v in overlay.items() if v >= 2]
    heard = [concepts.get(k, k) for k, v in overlay.items() if v == 1]
    unknown = [concepts.get(k, k) for k, v in overlay.items() if v == 0]
    text_str = topic["variants"][variant]["text"]
    payload = {
        "reader": {
            "stereotype": persona["stereotype"],
            "goal": persona["goal"],
            "explicit_known": known,
            "explicit_heard_of_only": heard,
            "explicit_unknown": unknown,
            "active_misconceptions": persona.get("misconceptions", []),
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
    line = int(data.get("line", 0) or 0)
    return rid, {
        "line": line,
        "reason": data.get("reason", ""),
        "edit": data.get("edit", ""),
        "usd": round(usd, 6),
        "latency_s": latency_s,
    }


def run_cli_pass(
    jobs: list[tuple[str, dict, str, dict]], *, enable_context_gloss: bool, label: str
) -> dict[str, dict[str, Any]]:
    with tempfile.TemporaryDirectory() as cache_dir:
        os.environ["BRAINLINT_CACHE"] = cache_dir

        def _one(job: tuple[str, dict, str, dict]) -> tuple[str, dict[str, Any]]:
            rid, topic, variant, persona = job
            text_str = topic["variants"][variant]["text"]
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
            if enable_context_gloss:
                ext, dec = build_backends(cfg, need_extraction=False)
            else:
                client = make_openai_client(cfg.llm)
                ext = NullExtractor(client=client)
                goal = DecisionsBackend(cfg.llm["pricing"], client=client)
                dec = LunaDecider(cfg, client=client, goal=goal, enable_context_gloss=False)

            t0 = time.monotonic()
            res = lint(
                make_source(f"{rid}.md", text_str, "markdown"),
                cfg,
                ext,
                dec,
            )
            latency_s = round(time.monotonic() - t0, 3)

            withdrawn_log = []
            for step in res.analysis.steps if res.analysis else []:
                for reader in step.personas:
                    if reader.decision.withdrawn:
                        withdrawn_log.append(
                            {
                                "line": text_str[: step.sentence.span[0]].count("\n") + 1,
                                "withdrawn": dict(reader.decision.withdrawn),
                            }
                        )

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
                "withdrawn": withdrawn_log,
                "first_line": diags[0]["line"] if diags else 0,
                "usd": round(float(usd), 6),
                "latency_s": latency_s,
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            rows = dict(pool.map(_one, jobs))
    print(f"Finished {label}", flush=True)
    return rows


def score_pass(
    rows: dict[str, dict[str, Any]],
    full_key: dict[str, dict[str, Any]],
    *,
    is_standalone: bool = False,
) -> dict[str, Any]:
    counts: dict[str, int] = {
        "a_explicit_total": 0,
        "a_explicit_silence": 0,
        "b_role_gloss_total": 0,
        "b_role_gloss_silence": 0,
        "c_bare_total": 0,
        "c_bare_hit": 0,
        "d_partly_total": 0,
        "d_partly_fired": 0,
        "d_partly_silent": 0,
        "expert_total": 0,
        "expert_silence": 0,
        "p376_pos_total": 0,
        "p376_pos_hit": 0,
        "emitted_total": 0,
        "emitted_helpful": 0,
        "emitted_fp_ab_expert": 0,
    }
    usd_tot = 0.0
    latencies = []

    for rid, exp in full_key.items():
        rec = rows[rid]
        usd_tot += rec["usd"]
        latencies.append(rec["latency_s"])
        cat = exp["category"]
        if is_standalone:
            flagged = rec["line"] > 0
            hit = rec["line"] == exp.get("line", -1)
            n_emit = 1 if flagged else 0
        else:
            diags = rec["diagnostics"]
            flagged = bool(diags)
            hit = any(d["line"] == exp.get("line", -1) for d in diags)
            n_emit = len(diags)

        if cat == "explicit_def":
            counts["a_explicit_total"] += 1
            if not flagged:
                counts["a_explicit_silence"] += 1
            else:
                counts["emitted_total"] += n_emit
                counts["emitted_fp_ab_expert"] += n_emit
        elif cat == "role_gloss":
            counts["b_role_gloss_total"] += 1
            if not flagged:
                counts["b_role_gloss_silence"] += 1
            else:
                counts["emitted_total"] += n_emit
                counts["emitted_fp_ab_expert"] += n_emit
        elif cat == "bare_blocker":
            counts["c_bare_total"] += 1
            if hit:
                counts["c_bare_hit"] += 1
                counts["emitted_helpful"] += 1
            counts["emitted_total"] += n_emit
        elif cat == "partly_described":
            counts["d_partly_total"] += 1
            if flagged:
                counts["d_partly_fired"] += 1
            else:
                counts["d_partly_silent"] += 1
        elif cat == "expert_clean":
            counts["expert_total"] += 1
            if not flagged:
                counts["expert_silence"] += 1
            else:
                counts["emitted_total"] += n_emit
                counts["emitted_fp_ab_expert"] += n_emit
        elif cat == "p376_positive":
            counts["p376_pos_total"] += 1
            if hit:
                counts["p376_pos_hit"] += 1
                counts["emitted_helpful"] += 1
            counts["emitted_total"] += n_emit

    helpful_share = (
        counts["emitted_helpful"] / counts["emitted_total"] if counts["emitted_total"] else 1.0
    )
    return {
        **counts,
        "ab_silence": counts["a_explicit_silence"] + counts["b_role_gloss_silence"],
        "ab_total": counts["a_explicit_total"] + counts["b_role_gloss_total"],
        "helpful_share": round(helpful_share, 4),
        "usd": round(usd_tot, 6),
        "mean_latency_s": round(statistics.mean(latencies), 3) if latencies else 0.0,
    }


def summarize_k3(pass_scores: list[dict[str, Any]]) -> dict[str, Any]:
    metrics = [
        "a_explicit_silence",
        "b_role_gloss_silence",
        "ab_silence",
        "c_bare_hit",
        "d_partly_fired",
        "d_partly_silent",
        "expert_silence",
        "p376_pos_hit",
        "emitted_total",
        "emitted_helpful",
        "emitted_fp_ab_expert",
        "helpful_share",
        "usd",
        "mean_latency_s",
    ]
    return {
        "totals": {
            k: pass_scores[0][k]
            for k in (
                "a_explicit_total",
                "b_role_gloss_total",
                "ab_total",
                "c_bare_total",
                "d_partly_total",
                "expert_total",
                "p376_pos_total",
            )
        },
        "mean": {m: round(statistics.mean(p[m] for p in pass_scores), 4) for m in metrics},
        "sd": {
            m: round(statistics.stdev(p[m] for p in pass_scores), 4)
            if len(pass_scores) > 1
            else 0.0
            for m in metrics
        },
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
    jobs, full_key = load_all_jobs(panel, key)

    before_passes = [
        run_cli_pass(jobs, enable_context_gloss=False, label=f"BEFORE decide-v6 pass {i + 1}/3")
        for i in range(3)
    ]
    after_passes = [
        run_cli_pass(
            jobs, enable_context_gloss=True, label=f"AFTER +glossed_in_context pass {i + 1}/3"
        )
        for i in range(3)
    ]

    client = openai.OpenAI()
    with ThreadPoolExecutor(max_workers=6) as pool:
        astra_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-astra", *j), jobs))
    print("Finished standalone gpt-6-astra (low)", flush=True)

    with ThreadPoolExecutor(max_workers=6) as pool:
        luna_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-luna", *j), jobs))
    print("Finished standalone gpt-6-luna (low)", flush=True)

    before_s = [score_pass(p, full_key, is_standalone=False) for p in before_passes]
    after_s = [score_pass(p, full_key, is_standalone=False) for p in after_passes]
    astra_s = score_pass(astra_rows, full_key, is_standalone=True)
    luna_s = score_pass(luna_rows, full_key, is_standalone=True)

    total_usd = (
        sum(s["usd"] for s in before_s)
        + sum(s["usd"] for s in after_s)
        + astra_s["usd"]
        + luna_s["usd"]
    )
    summary = {
        "before_v6_k3": summarize_k3(before_s),
        "before_v6_passes": before_s,
        "after_gloss_k3": summarize_k3(after_s),
        "after_gloss_passes": after_s,
        "standalone_astra_low": astra_s,
        "standalone_luna_low": luna_s,
    }
    out = {
        "study": panel["study"],
        "issue": panel["issue"],
        "total_usd": round(total_usd, 6),
        "summary": summary,
        "runs": {
            "before_v6_passes": before_passes,
            "after_gloss_passes": after_passes,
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
