"""Score displayed diagnostics at their original sentence and reader on frozen goldens."""

import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import read_source

ROOT = Path(__file__).resolve().parents[3]


def run():
    rows = []
    misplaced = []
    for path in sorted((ROOT / "tests/golden").glob("*.yaml")):
        case = yaml.safe_load(path.read_text())
        fixture = ROOT / "tests/fixtures/golden" / (path.stem + ".json")
        config = load_config(
            overrides={
                "lang": case["language"],
                "concepts": case.get("concepts") or {},
                "personas": case["personas"],
                "llm": {"backend": "replay", "fixtures": str(fixture)},
            }
        )
        result = lint(read_source(str(path.parent / case["text"]), "markdown"), config)
        steps = result.analysis.steps
        assert [s.sentence.text for s in steps] == [s["text"] for s in case["sentences"]], path
        preds = defaultdict(list)
        for diag in result.diagnostics:
            matched = next(
                (
                    n
                    for n, s in enumerate(steps)
                    if s.sentence.span[0] <= diag.start < s.sentence.span[1]
                ),
                None,
            )
            people = diag.metrics.get("personas")
            if matched is None or not people:
                misplaced.append(
                    {"case": path.stem, "line": diag.line, "rule": diag.rule_id, "personas": people}
                )
                continue
            for reader in people:
                preds[matched, reader].append(diag.rule_id)
        for n, sentence in enumerate(case["sentences"]):
            for reader, gold in sentence["expect"].items():
                rows.append(
                    {
                        "case": path.stem,
                        "n": sentence["n"],
                        "reader": reader,
                        "gold": gold["verdict"],
                        "strict": gold["strict"],
                        "predicted": preds[n, reader],
                    }
                )
    return rows, misplaced


def score(rows, hard_only):
    counts = defaultdict(Counter)
    for r in rows:
        if hard_only and r["strict"] != "hard":
            continue
        found = Counter(r["predicted"])
        target = r["gold"]
        if target != "ok":
            hit = bool(found[target])
            counts[target]["tp" if hit else "fn"] += 1
            found[target] -= int(hit)
        for rule, num in found.items():
            counts[rule]["fp"] += num
    output = {}
    for rule, c in sorted(counts.items()):
        positives = c["tp"] + c["fn"]
        predictions = c["tp"] + c["fp"]
        output[rule] = {
            "tp": c["tp"],
            "fp": c["fp"],
            "fn": c["fn"],
            "gold": positives,
            "predicted": predictions,
            "precision": c["tp"] / predictions if predictions else None,
            "recall": c["tp"] / positives if positives else None,
        }
    return output


if __name__ == "__main__":
    rows, misplaced = run()
    print(
        json.dumps(
            {
                "rows": len(rows),
                "hard_rows": sum(r["strict"] == "hard" for r in rows),
                "unassigned": misplaced,
                "hard": score(rows, True),
                "inclusive": score(rows, False),
                "observations": rows,
            },
            indent=2,
        )
    )
