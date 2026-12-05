"""Phase 1 benchmark for #356: Iterative Decisions+Luna arms vs Code vs Standalone gpt-6-astra.

Evaluates 6 arms on 24 fresh, disjoint EN/RU held-out readings (6 positives, 18 warranted silences).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

from engine import BudgetLedger, run_iterative_reader  # noqa: E402

from brainlint.config import load_config  # noqa: E402
from brainlint.diagnostics import LineIndex  # noqa: E402
from brainlint.linter import lint  # noqa: E402
from brainlint.llm import make_openai_extractor  # noqa: E402
from brainlint.models import Misconception, Persona  # noqa: E402
from brainlint.rules.decider import RuleDecider  # noqa: E402
from brainlint.sources import make_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402

ENABLED_RULES = ("MIS001", "LOD002", "LOD003")

ASTRA_PROMPT = {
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

ASTRA_SCHEMA = {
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


def persona_from_dict(p: dict) -> Persona:
    return Persona(
        id=p["id"],
        audience=p.get("audience", "secondary"),
        stereotype=p["stereotype"],
        goal=p["goal"],
        overlay=dict(p.get("overlay", {})),
        misconceptions=[Misconception(**m) for m in p.get("misconceptions", [])],
        load_ceiling=p.get("load_ceiling", 3),
        informativeness_floor=p.get("informativeness_floor", 0),
    )


def run_astra(ledger: BudgetLedger, family: dict, variant: str, persona_dict: dict) -> dict:
    lang = family["lang"]
    text = family["variants"][variant]
    concepts = family["concepts"]
    p = persona_dict
    known = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v >= 2]
    unknown = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v == 0]
    familiar = [concepts.get(k, k) for k, v in p.get("overlay", {}).items() if v == 1]
    user_payload = {
        "reader": {
            "stereotype": p["stereotype"],
            "goal": p["goal"],
            "explicit_known": known,
            "explicit_familiar": familiar,
            "explicit_unknown": unknown,
            "active_misconceptions": p.get("misconceptions", []),
        },
        "text": numbered(text),
    }
    t0 = time.monotonic()
    out_text, usd, _ = ledger.respond(
        {
            "model": "gpt-6-astra",
            "reasoning": {"effort": "low"},
            "max_output_tokens": 450,
            "input": [
                {"role": "system", "content": ASTRA_PROMPT[lang]},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "first_edit",
                    "strict": True,
                    "schema": ASTRA_SCHEMA,
                }
            },
        },
        tag="B_astra",
    )
    data = json.loads(out_text)
    return {
        "line": int(data["line"]),
        "rule": None,
        "quote": "",
        "reason": data["reason"].strip(),
        "edit": data["edit"].strip(),
        "all_findings": [data] if data["line"] > 0 else [],
        "usd": round(usd, 8),
        "calls": 1,
        "latency_s": round(time.monotonic() - t0, 3),
    }


def run_code_cli(family: dict, variant: str) -> dict[str, dict]:
    text = family["variants"][variant]
    cfg_dict = {
        "lang": family["lang"],
        "concepts": family["concepts"],
        "personas": family["personas"],
        "llm": {"backend": "openai"},
    }
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as fh:
        yaml.safe_dump(cfg_dict, fh, allow_unicode=True)
        cfg_path = Path(fh.name)
    try:
        config = load_config(cfg_path)
        source = make_source(f"{family['id']}-{variant}.md", text, "md")
        extractor = make_openai_extractor(config.llm)
        decider = RuleDecider(config)
        t0 = time.monotonic()
        res = lint(source, config, extractor, decider)
        dt = time.monotonic() - t0
        usage = res.analysis.usage or {}
        cost = float(usage.get("estimated_cost_usd") or 0.0)
        calls = int(usage.get("calls") or 0)
        out: dict[str, dict] = {}
        for p in family["personas"]:
            pid = p["id"]
            diags = [d for d in res.diagnostics if pid in d.metrics.get("personas", [])]
            if diags:
                first = diags[0]
                ev = (first.metrics.get("evidence") or {}).get(pid) or [{}]
                out[pid] = {
                    "line": first.line,
                    "rule": first.rule_id,
                    "quote": ev[0].get("quote", ""),
                    "reason": first.message,
                    "edit": first.metrics.get("advice", ""),
                    "all_findings": [
                        {
                            "line": d.line,
                            "rule": d.rule_id,
                            "quote": ((d.metrics.get("evidence") or {}).get(pid) or [{}])[0].get(
                                "quote", ""
                            ),
                            "reason": d.message,
                            "edit": d.metrics.get("advice", ""),
                        }
                        for d in diags
                    ],
                    "usd": round(cost / len(family["personas"]), 8),
                    "calls": calls,
                    "latency_s": round(dt, 3),
                }
            else:
                out[pid] = {
                    "line": 0,
                    "rule": None,
                    "quote": "",
                    "reason": "",
                    "edit": "",
                    "all_findings": [],
                    "usd": round(cost / len(family["personas"]), 8),
                    "calls": calls,
                    "latency_s": round(dt, 3),
                }
        return out
    finally:
        cfg_path.unlink(missing_ok=True)


def run_iterative_arm(
    ledger: BudgetLedger, family: dict, variant: str, persona_dict: dict, mode: str
) -> dict:
    text = family["variants"][variant]
    source = make_source(f"{family['id']}-{variant}.md", text, "md")
    _sections, sentences = split_source(source)
    index = LineIndex(source.text)
    line_of = {s.id: index.position(s.span[0])[0] for s in sentences}
    persona = persona_from_dict(persona_dict)
    res = run_iterative_reader(
        sentences=sentences,
        line_of=line_of,
        persona=persona,
        vocabulary=family["concepts"],
        lang=family["lang"],
        enabled_rules=ENABLED_RULES,
        ledger=ledger,
        mode=mode,
    )
    if res.findings:
        first = res.findings[0]
        return {
            "line": first.line,
            "rule": first.rule,
            "quote": first.quote,
            "reason": first.reason,
            "edit": first.edit,
            "all_findings": [
                {
                    "line": f.line,
                    "rule": f.rule,
                    "quote": f.quote,
                    "reason": f.reason,
                    "edit": f.edit,
                    "stage1_probs": f.stage1_probs,
                    "stage3_probs": f.stage3_probs,
                }
                for f in res.findings
            ],
            "withdrawn": [
                {
                    "line": f.line,
                    "rule": f.rule,
                    "quote": f.quote,
                    "reason": f.reason,
                    "withdrawn_reason": f.withdrawn_reason,
                    "stage1_probs": f.stage1_probs,
                    "stage3_probs": f.stage3_probs,
                }
                for f in res.withdrawn
            ],
            "step_traces": res.step_traces,
            "usd": res.usd,
            "calls": res.calls,
            "stage1_calls": res.stage1_calls,
            "stage2_calls": res.stage2_calls,
            "stage3_calls": res.stage3_calls,
            "latency_s": res.latency_s,
        }
    return {
        "line": 0,
        "rule": None,
        "quote": "",
        "reason": "",
        "edit": "",
        "all_findings": [],
        "withdrawn": [
            {
                "line": f.line,
                "rule": f.rule,
                "quote": f.quote,
                "reason": f.reason,
                "withdrawn_reason": f.withdrawn_reason,
                "stage1_probs": f.stage1_probs,
                "stage3_probs": f.stage3_probs,
            }
            for f in res.withdrawn
        ],
        "step_traces": res.step_traces,
        "usd": res.usd,
        "calls": res.calls,
        "stage1_calls": res.stage1_calls,
        "stage2_calls": res.stage2_calls,
        "stage3_calls": res.stage3_calls,
        "latency_s": res.latency_s,
    }


def main() -> None:
    load_env()
    panel = json.loads((HERE / "heldout.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "heldout-key.json").read_text(encoding="utf-8"))
    ledger = BudgetLedger(HERE / "ledger-heldout.json", cap_usd=1.50)

    arms = (
        "A_code",
        "B_astra",
        "I1_screen_luna_low_gate",
        "I2_screen_luna_none_gate",
        "I3_full_luna_low_gate",
        "I4_decisions_only_writer",
    )
    results: dict[str, dict[str, dict]] = {arm: {} for arm in arms}

    # 1. Run A_code (12 doc-variants)
    print("Running A_code (shipped deterministic code decider)...")
    for fam in panel["families"]:
        for variant in ("positive", "control"):
            per_persona = run_code_cli(fam, variant)
            for pid, row in per_persona.items():
                rid = f"{fam['id']}__{variant}__{pid}"
                results["A_code"][rid] = row

    # 2. Build 24 reading jobs
    jobs = []
    for fam in panel["families"]:
        for variant in ("positive", "control"):
            for p in fam["personas"]:
                rid = f"{fam['id']}__{variant}__{p['id']}"
                jobs.append((rid, fam, variant, p))

    # 3. Run B_astra in parallel (4 workers)
    print("Running B_astra (standalone gpt-6-astra low)...")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [(rid, pool.submit(run_astra, ledger, fam, var, p)) for rid, fam, var, p in jobs]
        for rid, fut in futs:
            results["B_astra"][rid] = fut.result()

    # 4. Run Iterative Arms I1..I4
    iter_modes = {
        "I1_screen_luna_low_gate": "screen_luna_low_gate",
        "I2_screen_luna_none_gate": "screen_luna_none_gate",
        "I3_full_luna_low_gate": "full_luna_low_gate",
        "I4_decisions_only_writer": "decisions_only_writer",
    }
    for arm_name, mode in iter_modes.items():
        print(f"Running {arm_name}...")
        with ThreadPoolExecutor(max_workers=4) as pool:
            futs = [
                (rid, pool.submit(run_iterative_arm, ledger, fam, var, p, mode))
                for rid, fam, var, p in jobs
            ]
            for rid, fut in futs:
                results[arm_name][rid] = fut.result()

    (HERE / "heldout-results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Print quick structural summary (line match on positives, silence on controls/experts)
    print("\n=== HELD-OUT STRUCTURAL SUMMARY (24 readings: 6 positives, 18 silences) ===")
    print(
        f"{'Arm':<26} {'Pos(/6)':>8} {'PosExact':>9} "
        f"{'Sil(/18)':>9} {'Total(/24)':>11} {'USD':>9} {'Calls':>6}"
    )
    for arm in arms:
        pos_hit = pos_exact = sil_ok = 0
        usd = 0.0
        calls = 0
        for rid, gt in key.items():
            row = results[arm][rid]
            usd += row["usd"]
            calls += row["calls"]
            emitted = row["line"] > 0
            if gt["needs_edit"]:
                if emitted:
                    pos_hit += 1
                    if row["line"] == gt["expected_line"]:
                        pos_exact += 1
            else:
                if not emitted:
                    sil_ok += 1
        print(
            f"{arm:<26} {pos_hit:>5}/6  {pos_exact:>6}/6  {sil_ok:>6}/18  "
            f"{pos_exact + sil_ok:>7}/24  ${usd:>7.4f} {calls:>6}"
        )

    print(f"\nTotal ledger USD: ${ledger.total_usd():.5f}")

    # Per-case breakdown
    print("\n=== PER-CASE BREAKDOWN ===")
    header = f"{'Reading':<32} {'Exp':>5} " + " ".join(f"{a[:10]:>10}" for a in arms)
    print(header)
    for rid, gt in key.items():
        exp = f"L{gt['expected_line']}" if gt["needs_edit"] else "OK"
        cells = []
        for arm in arms:
            row = results[arm][rid]
            if row["line"] == 0:
                cells.append("OK")
            else:
                r = f"/{row['rule']}" if row["rule"] else ""
                cells.append(f"L{row['line']}{r}")
        print(f"{rid:<32} {exp:>5} " + " ".join(f"{c:>10}" for c in cells))


if __name__ == "__main__":
    main()
