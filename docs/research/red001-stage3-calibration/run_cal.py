"""Pre-locked sealed calibration benchmark for #385 (RED001 Stage 3 floor 0.50 -> 0.30).

Compares 4 arms on 8 distinct EN+RU topics (24 cases covering genuine filler/paraphrase
and all 5 protected control classes across novice, target, and expert personas):
1. CLI `decider: luna` BEFORE (Stage 3 RED001 floor = 0.50), k=3 uncached.
2. CLI `decider: luna` AFTER (Stage 3 RED001 floor = 0.30, shipped #385), k=3 uncached.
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
    assert len(jobs) == len(key)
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


def run_cli_pass(
    jobs: list[tuple[str, dict, str, dict]], *, red001_floor: float, label: str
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
                    "concepts": {},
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

            def _obs(body: dict[str, Any], names: list[str], desc: str) -> dict:
                probs = orig_answers(body, names, desc)
                stage_events.append({"label": desc, "probs": dict(probs)})
                if red001_floor > 0.30 and desc.startswith("stage3"):
                    inp = json.loads(body["input"])
                    if inp.get("candidate_finding", {}).get("rule") == "RED001":
                        p = probs.get("genuine_blocker")
                        if p is not None and p < red001_floor:
                            return {**probs, "genuine_blocker": 0.0}
                return probs

            dec.goal.answers = _obs  # type: ignore[method-assign]
            t0 = time.monotonic()
            res = lint(make_source(f"{rid}.md", text_str, "markdown"), cfg, ext, dec)
            latency_s = round(time.monotonic() - t0, 3)

            diags = [
                {"rule_id": d.rule_id, "line": d.line, "message": d.message}
                for d in res.diagnostics
            ]
            usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
            return rid, {
                "diagnostics": diags,
                "usd": round(float(usd), 6),
                "latency_s": latency_s,
                "stage_events": stage_events,
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            rows = dict(pool.map(_one, jobs))
    print(f"Finished {label}", flush=True)
    return rows


def score_pass(
    rows: dict[str, dict[str, Any]],
    key: dict[str, dict[str, Any]],
    *,
    is_standalone: bool = False,
    red001_only: bool = False,
) -> dict[str, Any]:
    pos_hit = pos_any = ctrl_sil = exp_sil = emitted_total = emitted_helpful = harmful_cuts = 0
    usd_tot = 0.0
    lats = []
    for rid, exp in key.items():
        rec = rows[rid]
        usd_tot += rec["usd"]
        lats.append(rec["latency_s"])
        if is_standalone:
            flagged = rec["line"] > 0
            hit = rec["line"] == exp.get("line", -1)
            n_emit = 1 if flagged else 0
            cut = False  # audited manually from edit text
        else:
            diags = rec["diagnostics"]
            if red001_only:
                diags = [d for d in diags if d["rule_id"] == "RED001"]
            flagged = bool(diags)
            hit = any(d["line"] == exp.get("line", -1) and d["rule_id"] == "RED001" for d in diags)
            n_emit = len(diags)
            cut = exp.get("harmful_if_cut", False) and any(d["rule_id"] == "RED001" for d in diags)

        if exp["role"] == "positive":
            if flagged:
                pos_any += 1
            if hit:
                pos_hit += 1
                emitted_helpful += 1
            emitted_total += n_emit
        elif exp["role"] == "clean_control":
            if not flagged:
                ctrl_sil += 1
            else:
                emitted_total += n_emit
                if cut:
                    harmful_cuts += 1
        elif exp["role"] == "expert_control":
            if not flagged:
                exp_sil += 1
            else:
                emitted_total += n_emit
                if cut:
                    harmful_cuts += 1
    return {
        "pos_exact": pos_hit,
        "pos_any": pos_any,
        "clean_ctrl_silence": ctrl_sil,
        "expert_silence": exp_sil,
        "emitted_total": emitted_total,
        "emitted_helpful": emitted_helpful,
        "helpful_share": round(emitted_helpful / emitted_total, 4) if emitted_total else 1.0,
        "harmful_cuts": harmful_cuts,
        "usd": round(usd_tot, 6),
        "mean_latency_s": round(statistics.mean(lats), 3) if lats else 0.0,
    }


def summarize_k3(scores: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [
        "pos_exact",
        "pos_any",
        "clean_ctrl_silence",
        "expert_silence",
        "emitted_total",
        "emitted_helpful",
        "helpful_share",
        "harmful_cuts",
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
    jobs = build_jobs(panel, key)

    before_passes = [
        run_cli_pass(jobs, red001_floor=0.50, label=f"BEFORE floor=0.50 pass {i + 1}/3")
        for i in range(3)
    ]
    after_passes = [
        run_cli_pass(jobs, red001_floor=0.30, label=f"AFTER floor=0.30 pass {i + 1}/3")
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
    b_red = [score_pass(p, key, red001_only=True) for p in before_passes]
    a_all = [score_pass(p, key) for p in after_passes]
    a_red = [score_pass(p, key, red001_only=True) for p in after_passes]
    astra_s = score_pass(astra_rows, key, is_standalone=True)
    luna_s = score_pass(luna_rows, key, is_standalone=True)

    total_usd = (
        sum(s["usd"] for s in b_all) + sum(s["usd"] for s in a_all) + astra_s["usd"] + luna_s["usd"]
    )
    summary = {
        "before_050_whole_cli_k3": summarize_k3(b_all),
        "before_050_red001_only_k3": summarize_k3(b_red),
        "after_030_whole_cli_k3": summarize_k3(a_all),
        "after_030_red001_only_k3": summarize_k3(a_red),
        "standalone_astra_low": astra_s,
        "standalone_luna_low": luna_s,
    }
    out = {
        "study": panel["study"],
        "issue": panel["issue"],
        "total_usd": round(total_usd, 6),
        "summary": summary,
        "runs": {
            "before_050_passes": before_passes,
            "after_030_passes": after_passes,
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
