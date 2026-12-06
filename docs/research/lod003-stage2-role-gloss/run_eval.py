"""Pre-locked Phase A sealed benchmark for #387 (Stage 2 role-gloss recognition for LOD003).

Compares 4 arms on 40 cases (32 fresh 8-topic EN/RU 3-variant + expert cases with an
independently blind-authored key, plus all 8 #376 positive recall cases):
1. CLI `decider: luna` BEFORE (`decide-v6` Stage 2 prompt), k=3 uncached.
2. CLI `decider: luna` AFTER (`decide-v7` Stage 2 role-gloss prompt), k=3 uncached.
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

import brainlint.reader_decider as rd  # noqa: E402
from brainlint.backends import build_backends  # noqa: E402
from brainlint.config import load_config  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.sources import make_source  # noqa: E402

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}

DECIDE_V6_SYSTEM = (
    "You simulate one specific reader reading a text strictly in order, sentence by sentence.\n"
    "You can see ONLY the reader's profile, explicit knowledge overrides, active misconceptions,\n"
    "taught concepts so far, earlier sentences, and the current sentence. "
    "You cannot see later sentences.\n\n"
    "Rules:\n"
    "- Respect explicit_known: concepts listed there are ALREADY KNOWN by this reader "
    "— never flag them as undefined or missing.\n"
    "- Respect explicit_unknown and explicit_heard_of_only: explicit_unknown means unknown "
    "(level 0) and explicit_heard_of_only means the reader has only heard the name (level 1). "
    "Both override the reader's stereotype: flag LOD003 when an unfamiliar or heard-of-only "
    "technical term is essential to follow the step and is not explained.\n"
    "- Respect active_misconceptions: active_misconceptions ALWAYS hold for this reader "
    "regardless of their stereotype. If current_sentence OR code_before right before it "
    "conflicts with an active misconception without explicitly naming and correcting it, "
    "flag MIS001 (MIS001 takes priority over LOD003 and LOD002 when both apply).\n"
    "- Respect what earlier sentences or the current sentence itself already defined.\n"
    '- Return rule="none" unless this specific reader faces a concrete issue covered by '
    "enabled_rules (a comprehension barrier, dangling back-reference, or—when enabled—material "
    "clearly off their stated goal or pure empty filler). Do not invent stylistic nitpicks or "
    "ask for detail an expert already knows.\n"
    "- When returning a finding, quote MUST be an exact verbatim substring of "
    "current_sentence (or code_before if referencing code).\n"
    "- For LOD003, the edit MUST directly explain or gloss the exact quoted term itself "
    "(in plain words for this reader, without introducing new undefined jargon) where it stands "
    "or immediately before it, keeping the term when the reader needs it to follow the step. "
    "Never route around the quoted term by explaining only a neighboring symbol or formula. "
    "Recommend removing or replacing the term ONLY when the reader does not need the term "
    "itself to follow the step, and state why it can be replaced.\n"
    "- Write reason and smallest concrete author edit in the document language."
)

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
    return rid, {
        "line": int(data.get("line", 0) or 0),
        "reason": data.get("reason", ""),
        "edit": data.get("edit", ""),
        "usd": round(usd, 6),
        "latency_s": latency_s,
    }


def run_cli_pass(
    jobs: list[tuple[str, dict, str, dict]], *, use_v6: bool, label: str
) -> dict[str, dict[str, Any]]:
    orig_sys = rd.STAGE2_SYSTEM
    orig_ver = rd.DECISION_PROMPT_VERSION
    if use_v6:
        rd.STAGE2_SYSTEM = DECIDE_V6_SYSTEM
        rd.DECISION_PROMPT_VERSION = "decide-v6"
    try:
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
                    "usd": round(float(usd), 6),
                    "latency_s": latency_s,
                }

            with ThreadPoolExecutor(max_workers=6) as pool:
                rows = dict(pool.map(_one, jobs))
    finally:
        rd.STAGE2_SYSTEM = orig_sys
        rd.DECISION_PROMPT_VERSION = orig_ver
    print(f"Finished {label}", flush=True)
    return rows


def score_pass(
    rows: dict[str, dict[str, Any]],
    full_key: dict[str, dict[str, Any]],
    *,
    is_standalone: bool = False,
) -> dict[str, Any]:
    c: dict[str, int] = {
        "a_whole_silence": 0,
        "a_l4_silence": 0,
        "b_whole_silence": 0,
        "b_l4_silence": 0,
        "c_bare_hit": 0,
        "expert_silence": 0,
        "p376_pos_hit": 0,
        "emitted_total": 0,
        "emitted_helpful": 0,
    }
    usd_tot = 0.0
    lats = []
    for rid, exp in full_key.items():
        rec = rows[rid]
        usd_tot += rec["usd"]
        lats.append(rec["latency_s"])
        cat = exp["category"]
        if is_standalone:
            flagged = rec["line"] > 0
            l4_flagged = rec["line"] == 4
            hit = rec["line"] == exp.get("line", -1)
            n_emit = 1 if flagged else 0
        else:
            diags = rec["diagnostics"]
            flagged = bool(diags)
            l4_flagged = any(d["line"] == 4 and d["rule_id"] == "LOD003" for d in diags)
            hit = any(d["line"] == exp.get("line", -1) for d in diags)
            n_emit = len(diags)

        if cat == "explicit_def":
            if not flagged:
                c["a_whole_silence"] += 1
            if not l4_flagged:
                c["a_l4_silence"] += 1
            c["emitted_total"] += n_emit
        elif cat == "role_gloss":
            if not flagged:
                c["b_whole_silence"] += 1
            if not l4_flagged:
                c["b_l4_silence"] += 1
            c["emitted_total"] += n_emit
        elif cat == "bare_blocker":
            if hit:
                c["c_bare_hit"] += 1
                c["emitted_helpful"] += 1
            c["emitted_total"] += n_emit
        elif cat == "expert_clean":
            if not flagged:
                c["expert_silence"] += 1
            c["emitted_total"] += n_emit
        elif cat == "p376_positive":
            if hit:
                c["p376_pos_hit"] += 1
                c["emitted_helpful"] += 1
            c["emitted_total"] += n_emit

    helpful_share = c["emitted_helpful"] / c["emitted_total"] if c["emitted_total"] else 1.0
    return {
        **c,
        "ab_whole_silence": c["a_whole_silence"] + c["b_whole_silence"],
        "ab_l4_silence": c["a_l4_silence"] + c["b_l4_silence"],
        "helpful_share": round(helpful_share, 4),
        "usd": round(usd_tot, 6),
        "mean_latency_s": round(statistics.mean(lats), 3) if lats else 0.0,
    }


def summarize_k3(scores: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [
        "a_whole_silence",
        "a_l4_silence",
        "b_whole_silence",
        "b_l4_silence",
        "ab_whole_silence",
        "ab_l4_silence",
        "c_bare_hit",
        "expert_silence",
        "p376_pos_hit",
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
    jobs, full_key = load_all_jobs(panel, key)

    before_passes = [
        run_cli_pass(jobs, use_v6=True, label=f"BEFORE decide-v6 pass {i + 1}/3") for i in range(3)
    ]
    after_passes = [
        run_cli_pass(jobs, use_v6=False, label=f"AFTER decide-v7 pass {i + 1}/3") for i in range(3)
    ]

    client = openai.OpenAI()
    with ThreadPoolExecutor(max_workers=6) as pool:
        astra_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-astra", *j), jobs))
    print("Finished standalone gpt-6-astra (low)", flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        luna_rows = dict(pool.map(lambda j: run_standalone(client, "gpt-6-luna", *j), jobs))
    print("Finished standalone gpt-6-luna (low)", flush=True)

    b_s = [score_pass(p, full_key) for p in before_passes]
    a_s = [score_pass(p, full_key) for p in after_passes]
    astra_s = score_pass(astra_rows, full_key, is_standalone=True)
    luna_s = score_pass(luna_rows, full_key, is_standalone=True)

    total_usd = (
        sum(s["usd"] for s in b_s) + sum(s["usd"] for s in a_s) + astra_s["usd"] + luna_s["usd"]
    )
    summary = {
        "before_v6_k3": summarize_k3(b_s),
        "before_v6_passes": b_s,
        "after_v7_k3": summarize_k3(a_s),
        "after_v7_passes": a_s,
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
            "after_v7_passes": after_passes,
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
