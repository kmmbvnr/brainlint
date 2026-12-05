"""Run with uv run python -m tests.golden_runner. Mismatches are measurement data."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import PRIORITY, RuleDecider
from brainlint.sources import read_source

ROOT = Path(__file__).resolve().parent


def score(case, result):
    counts = defaultdict(Counter)
    disagreements = []
    actual = defaultdict(set)
    for d in result.diagnostics:
        anchors = [
            n
            for n, s in enumerate(result.analysis.sentences, 1)
            if d.start < s.span[1] and s.span[0] < d.end
        ]
        if not anchors:
            counts[d.rule_id]["FP"] += len(d.metrics["personas"])
            disagreements.append(f"{case['id']} invalid anchor {d.start}:{d.end} {d.rule_id}")
        for n in anchors:
            for persona in d.metrics["personas"]:
                actual[n, persona].add(d.rule_id)
    windows = set()
    for row in case["sentences"]:
        for persona, expect in row["expect"].items():
            n = row["n"]
            lo, hi = expect.get("window", [n, n])
            verdict = expect["verdict"]
            key = persona, lo, hi, verdict
            if key in windows:
                continue
            windows.add(key)
            # Alternatives can be specified on the first row of a repeated window.
            accepted = {verdict}
            for entry in case["sentences"][lo - 1 : hi]:
                accepted.update(entry["expect"][persona].get("alternatives", []))
            observed = [rule for i in range(lo, hi + 1) for rule in actual[i, persona]]
            hit = bool(accepted.intersection(observed)) or ("ok" in accepted and not observed)
            unexpected = [r for r in observed if r not in accepted]
            hard = expect["strict"] == "hard"
            if hard:
                if hit:
                    counts[verdict]["hit"] += 1
                else:
                    counts[verdict]["miss"] += 1
                for rule in unexpected:
                    counts[rule]["FP"] += 1
            elif not hit or unexpected:
                counts[verdict]["soft"] += 1
            if not hit or unexpected:
                disagreements.append(
                    f"{case['id']} {persona} {lo}-{hi} {expect['strict']} "
                    f"expected {sorted(accepted)}, got {observed or ['ok']}"
                )
    return counts, disagreements


def evaluate(cases, *, verbose=False):
    totals = defaultdict(Counter)
    for path in cases:
        case = yaml.safe_load(path.read_text(encoding="utf-8"))
        fixture = ROOT / "fixtures/golden" / (path.stem + ".json")
        config = load_config(
            overrides={
                "lang": case["language"],
                "personas": case["personas"],
                "concepts": case["concepts"],
                "llm": {"backend": "replay", "fixtures": str(fixture)},
            }
        )
        result = lint(
            read_source(str(path.parent / case["text"])), config, decider=RuleDecider(config)
        )
        if [s.text for s in result.analysis.sentences] != [s["text"] for s in case["sentences"]]:
            raise ValueError(f"{path}: sentence alignment failed")
        counts, details = score(case, result)
        for rule, row in counts.items():
            totals[rule].update(row)
        if verbose:
            for line in details:
                print(line)
    return totals


def main():
    cases = sorted((ROOT / "golden").glob("*.yaml"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*", metavar="CASE_ID", help="case IDs (default: all)")
    requested = set(parser.parse_args().cases)
    unknown = requested - {path.stem for path in cases}
    if unknown:
        parser.error("unknown case IDs: " + ", ".join(sorted(unknown)))
    if requested:
        cases = [path for path in cases if path.stem in requested]
    totals = evaluate(cases, verbose=True)
    print(f"\n{len(cases)} cases\n")
    print("| Rule | Hard hits | Hard misses | False positives | Soft disagreements |")
    print("|---|---:|---:|---:|---:|")
    for rule in sorted(set(PRIORITY) | totals.keys()):
        row = totals[rule]
        print(f"| {rule} | {row['hit']} | {row['miss']} | {row['FP']} | {row['soft']} |")


if __name__ == "__main__":
    main()
