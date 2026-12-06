"""k=3 sealed validation benchmark for #371: production decide-v5 vs standalone gpt-6-astra."""

from __future__ import annotations

import json
import os
import statistics
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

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


def run_astra(client: openai.OpenAI, topic: dict, variant: str, p: dict) -> dict:
    lang = topic["lang"]
    concepts = {k: (v["label"] if isinstance(v, dict) else v) for k, v in topic["concepts"].items()}
    known = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v >= 2]
    unknown = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v == 0]
    heard = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v == 1]
    text_str = topic["variants"][variant]["text"]
    payload = {
        "reader": {
            "stereotype": p["stereotype"],
            "goal": p["goal"],
            "explicit_known": known,
            "explicit_heard_of_only": heard,
            "explicit_unknown": unknown,
            "active_misconceptions": p.get("misconceptions", []),
        },
        "text": numbered(text_str),
    }
    t0 = time.monotonic()
    resp = client.responses.create(
        model="gpt-6-astra",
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
    u = resp.usage
    in_tok = int(getattr(u, "input_tokens", 0) or 0)
    cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
    out_tok = int(getattr(u, "output_tokens", 0) or 0)
    r_in, r_cache, r_out = RATES["gpt-6-astra"]
    usd = ((in_tok - cached) * r_in + cached * r_cache + out_tok * r_out) / 1_000_000
    data = json.loads(resp.output_text)
    line = int(data.get("line", 0) or 0)
    return {
        "line": line,
        "reason": data.get("reason", ""),
        "edit": data.get("edit", ""),
        "usd": round(usd, 6),
        "latency_s": round(time.monotonic() - t0, 3),
    }


def run_brainlint_pass(panel: dict, pass_idx: int) -> dict[str, dict]:
    with tempfile.TemporaryDirectory() as cache_dir:
        os.environ["BRAINLINT_CACHE"] = cache_dir
        jobs = []
        for topic in panel["topics"]:
            for variant in ("positive", "control"):
                text_str = topic["variants"][variant]["text"]
                for p in topic["personas"]:
                    jobs.append((topic, variant, p, text_str))

        def _one(job):
            topic, variant, p, text_str = job
            persona = dict(p, audience="primary")
            cfg = load_config(
                overrides={
                    "lang": topic["lang"],
                    "decider": "luna",
                    "llm": {"backend": "openai"},
                    "concepts": topic["concepts"],
                    "personas": [persona],
                }
            )
            t0 = time.monotonic()
            ext, dec = build_backends(cfg, need_extraction=False)
            res = lint(
                make_source(f"{topic['id']}-{variant}.md", text_str, "markdown"),
                cfg,
                ext,
                dec,
            )
            diags = [
                {"rule_id": d.rule_id, "line": d.line, "message": d.message}
                for d in res.diagnostics
            ]
            usd = (res.summary.get("llm") or {}).get("estimated_cost_usd") or 0.0
            rid = f"{topic['id']}__{variant}__{p['id']}"
            return rid, {
                "diagnostics": diags,
                "first_line": diags[0]["line"] if diags else 0,
                "usd": round(usd, 6),
                "latency_s": round(time.monotonic() - t0, 3),
            }

        with ThreadPoolExecutor(max_workers=6) as pool:
            rows = dict(pool.map(_one, jobs))
    print(f"Finished Brainlint pass {pass_idx + 1}", flush=True)
    return rows


def score_pass(rows: dict[str, dict], key: dict[str, dict], *, is_astra: bool = False) -> dict:
    pos_any = pos_exact = exp_sil = ctrl_sil = fp_total = tp_exact = 0
    usd_tot = 0.0
    for rid, exp in key.items():
        rec = rows[rid]
        usd_tot += rec["usd"]
        if is_astra:
            flagged = rec["line"] > 0
            hit_exact = rec["line"] == exp.get("line", -1)
        else:
            diags = rec["diagnostics"]
            flagged = bool(diags)
            hit_exact = any(d["line"] == exp.get("line", -1) for d in diags)
        if exp["expect"] == "finding":
            if flagged:
                pos_any += 1
            if hit_exact:
                pos_exact += 1
                tp_exact += 1
            elif flagged:
                fp_total += 1
        else:
            if not flagged:
                if rid.endswith("__expert"):
                    exp_sil += 1
                else:
                    ctrl_sil += 1
            else:
                fp_total += 1
    prec = tp_exact / (tp_exact + fp_total) if (tp_exact + fp_total) else 1.0
    return {
        "pos_any": pos_any,
        "pos_exact": pos_exact,
        "exp_sil": exp_sil,
        "ctrl_sil": ctrl_sil,
        "total_sil": exp_sil + ctrl_sil,
        "total_exact": pos_exact + exp_sil + ctrl_sil,
        "precision": round(prec, 3),
        "usd": round(usd_tot, 4),
    }


def main() -> None:
    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))["readings"]

    bl_passes = [run_brainlint_pass(panel, i) for i in range(3)]
    bl_scores = [score_pass(p, key) for p in bl_passes]

    client = openai.OpenAI()
    astra_jobs = [
        (topic, variant, p)
        for topic in panel["topics"]
        for variant in ("positive", "control")
        for p in topic["personas"]
    ]

    def _one_astra(job):
        topic, variant, p = job
        return f"{topic['id']}__{variant}__{p['id']}", run_astra(client, topic, variant, p)

    with ThreadPoolExecutor(max_workers=6) as pool:
        astra_rows = dict(pool.map(_one_astra, astra_jobs))
    astra_score = score_pass(astra_rows, key, is_astra=True)

    print("\n=== SEALED 8-TOPIC PANEL RESULTS ===", flush=True)
    for i, s in enumerate(bl_scores, 1):
        print(f"  Brainlint pass {i}: {s}", flush=True)
    mean_bl = {
        k: round(statistics.mean(s[k] for s in bl_scores), 2)
        for k in (
            "pos_any",
            "pos_exact",
            "exp_sil",
            "ctrl_sil",
            "total_sil",
            "total_exact",
            "precision",
            "usd",
        )
    }
    sd_bl = {
        k: round(statistics.stdev(s[k] for s in bl_scores), 2)
        for k in ("pos_any", "pos_exact", "exp_sil", "ctrl_sil", "total_exact")
    }
    print(f"  Brainlint MEAN (k=3): {mean_bl} (SD={sd_bl})", flush=True)
    print(f"  Astra (low, k=1):     {astra_score}", flush=True)

    print("\n=== PER-TOPIC POSITIVE RECALL (Brainlint k=3 vs Astra) ===", flush=True)
    for rid, exp in key.items():
        if exp["expect"] == "finding":
            bl_hits = sum(
                1 for p in bl_passes if any(d["line"] == exp["line"] for d in p[rid]["diagnostics"])
            )
            bl_rules = [
                [(d["rule_id"], d["line"]) for d in p[rid]["diagnostics"]] for p in bl_passes
            ]
            a_line = astra_rows[rid]["line"]
            print(
                f"  {rid:42s} exp={exp['rule']}@{exp['line']} | "
                f"BL={bl_hits}/3 {bl_rules} | Astra=L{a_line}",
                flush=True,
            )

    out = {
        "summary": {
            "brainlint_mean_k3": mean_bl,
            "brainlint_sd_k3": sd_bl,
            "brainlint_passes": bl_scores,
            "astra_low_k1": astra_score,
        },
        "runs": {
            "brainlint_v5": bl_passes,
            "standalone_astra_low": astra_rows,
        },
    }
    (HERE / "sealed-results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
