"""k=3 validation benchmark for #359: production LunaDecider vs standalone Astra & Luna.

Runs 3 independent uncached passes of production Brainlint (`decider: luna`, `NullExtractor`)
and standalone `gpt-6-luna (low)`, plus standalone `gpt-6-astra (low)`, across 8 non-mirrored
EN/RU topics (32 readings: 8 positives, 24 warranted silences).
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


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.strip().startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def numbered(text: str) -> str:
    return "\n".join(f"L{i}: {line}" for i, line in enumerate(text.splitlines(), 1))


def run_standalone(client: openai.OpenAI, model: str, topic: dict, variant: str, p: dict) -> dict:
    lang = topic["lang"]
    concepts = topic["concepts"]
    known = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v >= 2]
    unknown = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v == 0]
    familiar = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v == 1]
    payload = {
        "reader": {
            "stereotype": p["stereotype"],
            "goal": p["goal"],
            "explicit_known": known,
            "explicit_familiar": familiar,
            "explicit_unknown": unknown,
            "active_misconceptions": p.get("misconceptions", []),
        },
        "text": numbered(topic["variants"][variant]),
    }
    t0 = time.monotonic()
    data = None
    tot_usd = 0.0
    for _attempt in range(2):
        resp = client.responses.create(
            model=model,
            reasoning={"effort": "low"},
            store=False,
            max_output_tokens=1000,
            input=[
                {"role": "system", "content": WHOLE_DOC_PROMPT[lang]},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "first_edit",
                    "strict": True,
                    "schema": WHOLE_DOC_SCHEMA,
                }
            },
        )
        u = resp.usage
        inp = int(getattr(u, "input_tokens", 0) or 0)
        cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
        out = int(getattr(u, "output_tokens", 0) or 0)
        rate, disc, out_rate = RATES[model]
        tot_usd += (max(0, inp - cached) * rate + cached * disc + out * out_rate) / 1e6
        raw = getattr(resp, "output_text", None) or ""
        try:
            parsed = json.loads(raw)
        except ValueError:
            continue
        if isinstance(parsed, dict) and "line" in parsed:
            data = parsed
            break
    dt = time.monotonic() - t0
    if data is None:
        return {
            "line": 0,
            "rule": None,
            "reason": "",
            "edit": "",
            "abstained_error": True,
            "usd": round(tot_usd, 8),
            "latency_s": round(dt, 3),
        }
    return {
        "line": int(data["line"]),
        "rule": None,
        "reason": data["reason"].strip(),
        "edit": data["edit"].strip(),
        "usd": round(tot_usd, 8),
        "latency_s": round(dt, 3),
    }


def run_brainlint_doc(topic: dict, variant: str) -> dict[str, dict]:
    cfg = load_config(
        overrides={
            "lang": topic["lang"],
            "decider": "luna",
            "concepts": topic["concepts"],
            "personas": topic["personas"],
            "llm": {"backend": "openai"},
        }
    )
    source = make_source(f"{topic['id']}-{variant}.md", topic["variants"][variant], "md")
    t0 = time.monotonic()
    extractor, decider = build_backends(cfg, need_extraction=False)
    res = lint(source, cfg, extractor, decider)
    dt = time.monotonic() - t0
    usage = res.analysis.usage or {}
    cost = float(usage.get("estimated_cost_usd") or 0.0)
    out: dict[str, dict] = {}
    for p in topic["personas"]:
        pid = p["id"]
        diags = [d for d in res.diagnostics if pid in d.metrics.get("personas", [])]
        if diags:
            first = diags[0]
            ev = (first.metrics.get("evidence") or {}).get(pid) or [{}]
            out[pid] = {
                "line": first.line,
                "rule": first.rule_id,
                "quote": ev[0].get("quote", ""),
                "reason": ev[0].get("detail", first.message),
                "edit": ev[0].get("edit", ""),
                "count": len(diags),
                "usd": round(cost / len(topic["personas"]), 8),
                "latency_s": round(dt, 3),
            }
        else:
            out[pid] = {
                "line": 0,
                "rule": None,
                "quote": "",
                "reason": "",
                "edit": "",
                "count": 0,
                "usd": round(cost / len(topic["personas"]), 8),
                "latency_s": round(dt, 3),
            }
    return out


def score_run(run_data: dict[str, dict], key: dict[str, dict]) -> dict:
    pos_hit = pos_exact = sil_all = sil_expert = sil_ctrl = 0
    emitted_total = emitted_true = 0
    tot_usd = 0.0
    latencies = []
    for rid, gt in key.items():
        row = run_data[rid]
        tot_usd += row["usd"]
        latencies.append(row["latency_s"])
        emitted = row["line"] > 0
        if emitted:
            emitted_total += 1
        if gt["needs_edit"]:
            if emitted:
                pos_hit += 1
                if row["line"] == gt["expected_line"]:
                    pos_exact += 1
                    emitted_true += 1
        else:
            if not emitted:
                sil_all += 1
                if rid.endswith("__expert"):
                    sil_expert += 1
                else:
                    sil_ctrl += 1
    return {
        "pos_hit": pos_hit,
        "pos_exact": pos_exact,
        "sil_all": sil_all,
        "sil_expert": sil_expert,
        "sil_ctrl": sil_ctrl,
        "total_exact": pos_exact + sil_all,
        "precision": round(emitted_true / emitted_total, 4) if emitted_total else 1.0,
        "usd": round(tot_usd, 6),
        "mean_latency_s": round(sum(latencies) / len(latencies), 3),
    }


def main() -> None:
    load_env()
    panel = json.loads((HERE / "panel.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "panel-key.json").read_text(encoding="utf-8"))
    client = openai.OpenAI(max_retries=3, timeout=90)

    jobs = []
    for topic in panel["topics"]:
        for variant in ("positive", "control"):
            for p in topic["personas"]:
                jobs.append((f"{topic['id']}__{variant}__{p['id']}", topic, variant, p))

    all_results: dict[str, list[dict[str, dict]]] = {
        "brainlint_luna": [],
        "standalone_luna_low": [],
        "standalone_astra_low": [],
    }

    # 1. Production Brainlint decider: luna (k=3 independent uncached passes)
    for k in range(1, 4):
        print(f"Running production Brainlint (decider: luna, NullExtractor) pass {k}/3...")
        with tempfile.TemporaryDirectory() as cache_tmp:
            os.environ["BRAINLINT_CACHE"] = cache_tmp
            run_map: dict[str, dict] = {}
            doc_jobs = [(t, v) for t in panel["topics"] for v in ("positive", "control")]
            with ThreadPoolExecutor(max_workers=4) as pool:
                futs = [(t["id"], v, pool.submit(run_brainlint_doc, t, v)) for t, v in doc_jobs]
                for tid, v, fut in futs:
                    per_p = fut.result()
                    for pid, row in per_p.items():
                        run_map[f"{tid}__{v}__{pid}"] = row
            all_results["brainlint_luna"].append(run_map)
            sc = score_run(run_map, key)
            print(
                f"  pass {k}: pos_exact={sc['pos_exact']}/8  sil={sc['sil_all']}/24 "
                f"(exp={sc['sil_expert']}/16 ctrl={sc['sil_ctrl']}/8)  "
                f"prec={sc['precision']:.2f}  usd=${sc['usd']:.4f}  lat={sc['mean_latency_s']:.2f}s"
            )
    os.environ.pop("BRAINLINT_CACHE", None)

    # 2. Standalone gpt-6-luna (low), k=3
    for k in range(1, 4):
        print(f"Running standalone gpt-6-luna (low) pass {k}/3...")
        run_map = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = [
                (rid, pool.submit(run_standalone, client, "gpt-6-luna", t, v, p))
                for rid, t, v, p in jobs
            ]
            for rid, fut in futs:
                run_map[rid] = fut.result()
        all_results["standalone_luna_low"].append(run_map)
        sc = score_run(run_map, key)
        print(
            f"  pass {k}: pos_exact={sc['pos_exact']}/8  sil={sc['sil_all']}/24 "
            f"(exp={sc['sil_expert']}/16 ctrl={sc['sil_ctrl']}/8)  "
            f"prec={sc['precision']:.2f}  usd=${sc['usd']:.4f}  lat={sc['mean_latency_s']:.2f}s"
        )

    # 3. Standalone gpt-6-astra (low), k=1
    print("Running standalone gpt-6-astra (low) pass 1/1...")
    run_map = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            (rid, pool.submit(run_standalone, client, "gpt-6-astra", t, v, p))
            for rid, t, v, p in jobs
        ]
        for rid, fut in futs:
            run_map[rid] = fut.result()
    all_results["standalone_astra_low"].append(run_map)
    sc = score_run(run_map, key)
    print(
        f"  pass 1: pos_exact={sc['pos_exact']}/8  sil={sc['sil_all']}/24 "
        f"(exp={sc['sil_expert']}/16 ctrl={sc['sil_ctrl']}/8)  "
        f"prec={sc['precision']:.2f}  usd=${sc['usd']:.4f}  lat={sc['mean_latency_s']:.2f}s"
    )

    summary = {}
    print("\n=== k=3 SUMMARY (8 distinct EN/RU topics, 32 readings: 8 positives, 24 silences) ===")
    for arm, runs in all_results.items():
        scores = [score_run(r, key) for r in runs]
        summary[arm] = {
            "runs": scores,
            "mean_pos_exact": round(statistics.mean(s["pos_exact"] for s in scores), 2),
            "sd_pos_exact": round(
                statistics.stdev(s["pos_exact"] for s in scores) if len(scores) > 1 else 0.0, 2
            ),
            "mean_sil_all": round(statistics.mean(s["sil_all"] for s in scores), 2),
            "sd_sil_all": round(
                statistics.stdev(s["sil_all"] for s in scores) if len(scores) > 1 else 0.0, 2
            ),
            "mean_total": round(statistics.mean(s["total_exact"] for s in scores), 2),
            "mean_precision": round(statistics.mean(s["precision"] for s in scores), 4),
            "mean_usd": round(statistics.mean(s["usd"] for s in scores), 5),
            "mean_latency_s": round(statistics.mean(s["mean_latency_s"] for s in scores), 3),
        }
        s = summary[arm]
        print(
            f"{arm:<22} PosExact={s['mean_pos_exact']:.2f}±{s['sd_pos_exact']:.2f}/8  "
            f"Sil={s['mean_sil_all']:.2f}±{s['sd_sil_all']:.2f}/24  "
            f"Total={s['mean_total']:.2f}/32  Prec={s['mean_precision']:.2f}  "
            f"USD=${s['mean_usd']:.4f}  Lat={s['mean_latency_s']:.2f}s"
        )

    (HERE / "k3-results.json").write_text(
        json.dumps({"summary": summary, "runs": all_results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
