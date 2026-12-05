"""Phase 3 benchmark for #356: Run iterative Decisions+Luna across all 30 golden cases."""

from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from engine import BudgetLedger, run_iterative_reader  # noqa: E402

from brainlint.config import load_config  # noqa: E402
from brainlint.diagnostics import Diagnostic, LineIndex, Severity  # noqa: E402
from brainlint.linter import Analysis, LintResult  # noqa: E402
from brainlint.models import Extraction  # noqa: E402
from brainlint.pipeline import SentenceStep  # noqa: E402
from brainlint.sources import read_source  # noqa: E402
from brainlint.splitter import split_source  # noqa: E402
from tests.golden_runner import score  # noqa: E402

ENABLED_RULES = ("MIS001", "LOD002", "LOD003")


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.strip().startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def run_one_golden(path: Path, ledger: BudgetLedger) -> dict:
    case = yaml.safe_load(path.read_text(encoding="utf-8"))
    config = load_config(
        overrides={
            "lang": case["language"],
            "personas": case["personas"],
            "concepts": case["concepts"],
        }
    )
    personas = config.require_personas()
    source = read_source(str(path.parent / case["text"]))
    sections, sentences = split_source(source)
    index = LineIndex(source.text)
    line_of = {s.id: index.position(s.span[0])[0] for s in sentences}
    sent_by_id = {s.id: s for s in sentences}
    headings = {
        s.id: next((sec.title for sec in sections if sec.id == s.section), None) for s in sentences
    }

    diags_gated: list[Diagnostic] = []
    diags_nogate: list[Diagnostic] = []
    tot_usd = 0.0
    s1_c = s2_c = s3_c = 0

    for persona in personas.personas:
        res = run_iterative_reader(
            sentences=sentences,
            line_of=line_of,
            persona=persona,
            vocabulary=personas.concepts,
            lang=config.lang,
            enabled_rules=ENABLED_RULES,
            ledger=ledger,
            mode="screen_luna_low_gate",
            screen_threshold=0.70,
            gate_blocker_threshold=0.30,
            gate_covered_threshold=0.50,
            gate_resolved_threshold=0.50,
            heading_by_sid=headings,
        )
        tot_usd += res.usd
        s1_c += res.stage1_calls
        s2_c += res.stage2_calls
        s3_c += res.stage3_calls

        def to_diags(findings, p=persona):
            out = []
            for f in findings:
                s = sent_by_id[f.sentence_id]
                line, col = index.position(s.span[0])
                eline, ecol = index.position(s.span[1])
                out.append(
                    Diagnostic(
                        rule_id=f.rule,
                        severity=Severity.WARNING if p.audience == "primary" else Severity.INFO,
                        message=f.reason,
                        path=source.path,
                        start=s.span[0],
                        end=s.span[1],
                        line=line,
                        column=col,
                        end_line=eline,
                        end_column=ecol,
                        metrics={"personas": [p.id], "quote": f.quote, "advice": f.edit},
                    )
                )
            return out

        diags_gated.extend(to_diags(res.findings))
        all_s2 = sorted(
            [*res.findings, *res.withdrawn], key=lambda f: int(f.sentence_id.lstrip("s"))
        )
        diags_nogate.extend(to_diags(all_s2))

    steps = [SentenceStep(sentence=s, extraction=Extraction(), personas=()) for s in sentences]
    analysis = Analysis(
        path=source.path,
        lang=config.lang,
        backend="openai",
        personas=personas,
        sections=sections,
        steps=steps,
    )
    cg, _ = score(
        case, LintResult(path=source.path, diagnostics=diags_gated, analysis=analysis, summary={})
    )
    cn, _ = score(
        case, LintResult(path=source.path, diagnostics=diags_nogate, analysis=analysis, summary={})
    )
    return {
        "id": case["id"],
        "usd": round(tot_usd, 8),
        "s1": s1_c,
        "s2": s2_c,
        "s3": s3_c,
        "gated": {k: dict(v) for k, v in cg.items()},
        "nogate": {k: dict(v) for k, v in cn.items()},
    }


def main() -> None:
    load_env()
    ledger = BudgetLedger(HERE / "ledger-goldens.json", cap_usd=1.00)
    cases = sorted((ROOT / "tests/golden").glob("*.yaml"))
    print(f"Running iterative Decisions+Luna across {len(cases)} golden cases...")
    rows = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = [(p.stem, pool.submit(run_one_golden, p, ledger)) for p in cases]
        for _stem, fut in futs:
            r = fut.result()
            rows.append(r)

    (HERE / "goldens-results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    for label in ("gated", "nogate"):
        totals = defaultdict(Counter)
        for r in rows:
            for rule, counts in r[label].items():
                totals[rule].update(counts)
        print(f"\n=== 30 GOLDENS ({label}) ===")
        print(f"{'Rule':<8} {'Hits':>6} {'Miss':>6} {'FP':>6}")
        for rule in ("LOD002", "LOD003", "MIS001", "ok"):
            c = totals[rule]
            print(f"{rule:<8} {c['hit']:>6} {c['miss']:>6} {c['FP']:>6}")

    tot_usd = sum(r["usd"] for r in rows)
    tot_s1 = sum(r["s1"] for r in rows)
    tot_s2 = sum(r["s2"] for r in rows)
    tot_s3 = sum(r["s3"] for r in rows)
    pct = 100 * tot_s2 / tot_s1
    print(
        f"\nTotal golden USD: ${tot_usd:.5f} (s1={tot_s1}, s2={tot_s2} [{pct:.1f}%], s3={tot_s3})"
    )


if __name__ == "__main__":
    main()
