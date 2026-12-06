"""Pre-locked sealed promotion-bar benchmark for #382 (REF001 and RED001).

Runs three arms on the exact same 10-topic EN+RU panel (30 cases):
1. Shipped Brainlint CLI pipeline (`decider: luna`, default 5 rules), k=3 uncached passes,
   with a read-only observer recording Stage 1 / Stage 2 / Stage 3 traces for attribution.
2. Standalone whole-document `gpt-6-astra` (reasoning effort: low), k=1.
3. Standalone whole-document `gpt-6-luna` (reasoning effort: low), k=1.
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
from brainlint.sources import make_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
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


def build_jobs(panel: dict[str, Any], key: dict[str, Any]) -> list[tuple[str, dict, str, dict]]:
    jobs = []
    for topic in panel["topics"]:
        personas_by_id = {p["id"]: p for p in topic["personas"]}
        for variant in ("positive", "control"):
            for pid, persona in personas_by_id.items():
                rid = f"{topic['id']}__{variant}__{pid}"
                if rid in key:
                    jobs.append((rid, topic, variant, persona))
    assert len(jobs) == len(key), f"Mismatch: {len(jobs)} jobs vs {len(key)} key entries"
    return jobs


def run_standalone(
    client: openai.OpenAI,
    model: str,
    rid: str,
    topic: dict[str, Any],
    variant: str,
    persona: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    lang = topic["lang"]
    text_str = topic["variants"][variant]["text"]
    payload = {
        "reader": {
            "stereotype": persona["stereotype"],
            "goal": persona["goal"],
            "explicit_known": [],
            "explicit_heard_of_only": [],
            "explicit_unknown": [],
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
    jobs: list[tuple[str, dict, str, dict]], pass_idx: int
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
            ext, dec = build_backends(cfg, need_extraction=False)
            stage_events: list[dict[str, Any]] = []
            orig_answers = dec.goal.answers

            def _observed_answers(body: dict[str, Any], names: list[str], label: str) -> dict:
                probs = orig_answers(body, names, label)
                stage_events.append({"label": label, "probs": dict(probs)})
                return probs

            dec.goal.answers = _observed_answers  # type: ignore[method-assign]

            t0 = time.monotonic()
            res = lint(
                make_source(f"{topic['id']}-{variant}.md", text_str, "markdown"),
                cfg,
                ext,
                dec,
            )
            latency_s = round(time.monotonic() - t0, 3)

            step_trace = []
            for step in res.analysis.steps if res.analysis else []:
                s = step.sentence
                line_no = text_str[: s.span[0]].count("\n") + 1
                for reader in step.personas:
                    d = reader.decision
                    step_trace.append(
                        {
                            "sentence_id": s.id,
                            "line": line_no,
                            "text": s.text,
                            "candidates": [
                                {"rule": sig.rule_id, "quote": sig.quote, "detail": sig.detail}
                                for sig in d.candidates
                            ],
                            "signals": [
                                {"rule": sig.rule_id, "quote": sig.quote} for sig in d.signals
                            ],
                            "withdrawn": dict(d.withdrawn),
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
                "first_line": diags[0]["line"] if diags else 0,
                "usd": round(float(usd), 6),
                "latency_s": latency_s,
                "stage_events": stage_events,
                "steps": step_trace,
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            rows = dict(pool.map(_one, jobs))
    print(f"Finished Brainlint CLI pass {pass_idx + 1}/3", flush=True)
    return rows


def score_group(
    rows: dict[str, dict[str, Any]],
    key: dict[str, dict[str, Any]],
    *,
    group: str | None = None,
    is_standalone: bool = False,
) -> dict[str, Any]:
    subset = {rid: exp for rid, exp in key.items() if group is None or exp["group"] == group}
    pos_total = ctrl_total = exp_total = 0
    pos_exact = pos_any = ctrl_sil = exp_sil = 0
    emitted_total = emitted_helpful = harmful_edits = 0
    usd_tot = 0.0
    latencies = []

    for rid, exp in subset.items():
        rec = rows[rid]
        usd_tot += rec["usd"]
        latencies.append(rec["latency_s"])
        if is_standalone:
            flagged = rec["line"] > 0
            hit_exact = rec["line"] == exp.get("line", -1)
            emitted_count = 1 if flagged else 0
            is_cut_harm = flagged and exp.get("harmful_if_flagged", False)
        else:
            diags = rec["diagnostics"]
            flagged = bool(diags)
            hit_exact = any(
                d["line"] == exp.get("line", -1) and d["rule_id"] == exp.get("rule") for d in diags
            )
            emitted_count = len(diags)
            is_cut_harm = exp.get("harmful_if_flagged", False) and any(
                d["rule_id"] == "RED001" for d in diags
            )

        if exp["role"] == "positive":
            pos_total += 1
            if flagged:
                pos_any += 1
            if hit_exact:
                pos_exact += 1
                emitted_helpful += 1
            emitted_total += emitted_count
        elif exp["role"] == "clean_control":
            ctrl_total += 1
            if not flagged:
                ctrl_sil += 1
            else:
                emitted_total += emitted_count
                if is_cut_harm:
                    harmful_edits += 1
        elif exp["role"] == "expert_control":
            exp_total += 1
            if not flagged:
                exp_sil += 1
            else:
                emitted_total += emitted_count
                if is_cut_harm:
                    harmful_edits += 1

    helpful_share = (emitted_helpful / emitted_total) if emitted_total else 1.0
    return {
        "pos_exact": pos_exact,
        "pos_any": pos_any,
        "pos_total": pos_total,
        "clean_ctrl_silence": ctrl_sil,
        "clean_ctrl_total": ctrl_total,
        "expert_silence": exp_sil,
        "expert_total": exp_total,
        "emitted_total": emitted_total,
        "emitted_helpful": emitted_helpful,
        "helpful_share": round(helpful_share, 4),
        "harmful_edits": harmful_edits,
        "usd": round(usd_tot, 6),
        "mean_latency_s": round(statistics.mean(latencies), 3) if latencies else 0.0,
        "total_latency_s": round(sum(latencies), 3),
    }


def summarize_k3(pass_scores: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [
        "pos_exact",
        "pos_any",
        "clean_ctrl_silence",
        "expert_silence",
        "emitted_total",
        "emitted_helpful",
        "helpful_share",
        "harmful_edits",
        "usd",
        "mean_latency_s",
    ]
    out: dict[str, Any] = {
        "totals": {
            "pos_total": pass_scores[0]["pos_total"],
            "clean_ctrl_total": pass_scores[0]["clean_ctrl_total"],
            "expert_total": pass_scores[0]["expert_total"],
        },
        "mean": {},
        "sd": {},
    }
    for k in keys:
        vals = [p[k] for p in pass_scores]
        out["mean"][k] = round(statistics.mean(vals), 4)
        out["sd"][k] = round(statistics.stdev(vals), 4) if len(vals) > 1 else 0.0
    return out


def attribute_stage(rec: dict[str, Any], target_line: int, target_rule: str) -> str:
    """Attribute a miss on a positive case to Stage 1, Stage 2, or Stage 3."""
    target_steps = [s for s in rec["steps"] if s["line"] == target_line]
    if not target_steps:
        return "parser/line_mismatch"
    step = target_steps[0]
    sid = step["sentence_id"]
    if target_rule in step["withdrawn"]:
        return f"stage3_withdrawn:{step['withdrawn'][target_rule]}"
    if any(c["rule"] == target_rule for c in step["candidates"]):
        return "stage3_other"
    if step["candidates"]:
        return f"stage2_picked_other:{[c['rule'] for c in step['candidates']]}"
    s1_events = [e for e in rec["stage_events"] if f"stage1 screen for {sid}," in e["label"]]
    if not s1_events:
        return "stage1_not_called"
    probs = s1_events[0]["probs"]
    p_rule = probs.get(target_rule)
    p_stumble = probs.get("stumble")
    if p_rule is not None and p_rule < 0.70 and (p_stumble is None or p_stumble < 0.70):
        return f"stage1_screen_below_threshold(rule={p_rule:.2f},stumble={p_stumble})"
    return f"stage2_abstained(stage1_probs={probs})"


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
    jobs = build_jobs(panel, key)

    cli_passes = [run_cli_pass(jobs, i) for i in range(3)]

    client = openai.OpenAI()
    with ThreadPoolExecutor(max_workers=6) as pool:
        astra_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-astra", *j), jobs))
    print("Finished standalone gpt-6-astra (low)", flush=True)

    with ThreadPoolExecutor(max_workers=6) as pool:
        luna_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-luna", *j), jobs))
    print("Finished standalone gpt-6-luna (low)", flush=True)

    summary: dict[str, Any] = {}
    for grp in ("REF001", "RED001", "ALL"):
        g = None if grp == "ALL" else grp
        cli_s = [score_group(p, key, group=g, is_standalone=False) for p in cli_passes]
        summary[grp] = {
            "cli_luna_k3": summarize_k3(cli_s),
            "cli_luna_passes": cli_s,
            "standalone_astra_low": score_group(astra_rows, key, group=g, is_standalone=True),
            "standalone_luna_low": score_group(luna_rows, key, group=g, is_standalone=True),
        }

    # Collect stage attributions for every CLI miss and every CLI false/harmful finding across k=3.
    attributions: dict[str, list[dict[str, Any]]] = {"misses": [], "false_or_harmful": []}
    for pi, p in enumerate(cli_passes, 1):
        for rid, exp in key.items():
            rec = p[rid]
            diags = rec["diagnostics"]
            if exp["role"] == "positive":
                hit = any(d["line"] == exp["line"] and d["rule_id"] == exp["rule"] for d in diags)
                if not hit:
                    attributions["misses"].append(
                        {
                            "pass": pi,
                            "case": rid,
                            "expected_rule": exp["rule"],
                            "expected_line": exp["line"],
                            "emitted": diags,
                            "stage": attribute_stage(rec, exp["line"], exp["rule"]),
                        }
                    )
            else:
                if diags:
                    attributions["false_or_harmful"].append(
                        {
                            "pass": pi,
                            "case": rid,
                            "role": exp["role"],
                            "control_class": exp.get("control_class"),
                            "harmful_if_flagged": exp.get("harmful_if_flagged", False),
                            "emitted": diags,
                        }
                    )

    total_usd = (
        sum(s["usd"] for s in summary["ALL"]["cli_luna_passes"])
        + summary["ALL"]["standalone_astra_low"]["usd"]
        + summary["ALL"]["standalone_luna_low"]["usd"]
    )

    out = {
        "study": panel["study"],
        "issue": panel["issue"],
        "total_usd": round(total_usd, 6),
        "summary": summary,
        "attributions": attributions,
        "runs": {
            "cli_luna_passes": cli_passes,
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
