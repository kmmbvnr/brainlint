"""Check editorial row alignment and reproduce the published D9 matching counts."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d9-evaluation"))
from score import CORPUS, measure  # noqa: E402


def rows(name):
    with (HERE / name).open() as stream:
        return list(csv.DictReader(stream))


def verify(run):
    pairs = json.loads((run / "rows.json").read_bytes())
    diffs = rows("warning-diff.csv")
    marks = rows("marks.csv")
    first = {row["document"]: row for row in rows("first-and-keeps.csv")}
    counts = Counter()
    for doc, expected in pairs.items():
        diff = [d for d in diffs if d["document"] == doc]
        assert len(diff) == len(expected)
        for row, observed in zip(diff, expected, strict=True):
            for key in ("before", "after", "rule", "line", "status"):
                assert row[key] == str(observed[key] or ""), (doc, key, row)
        warnings = json.loads((run / "15e0fb7" / f"{doc}.json").read_bytes())["diagnostics"]
        assert first[doc]["first_action"] == warnings[0]["message"]
        original = yaml.safe_load((CORPUS / "annotations" / f"{doc}.yaml").read_bytes())
        labels = [m for m in marks if m["document"] == doc]
        judgments = [{"answers_marks": []} for _ in warnings]
        for i, (mark, label) in enumerate(zip(original["marks"], labels, strict=True), 1):
            assert (
                int(label["line"]) == mark["line"] and label["reader_question"] == mark["question"]
            )
            if label["action"]:
                judgments[int(label["action"]) - 1]["answers_marks"].append(i)
        matched, _ = measure(original, warnings, judgments)
        for metric, field in (
            ("rule_line", "rule_line"),
            ("overlap", "evidence_overlap"),
            ("meaning", "action"),
        ):
            actual = {i: int(m[field]) for i, m in enumerate(labels, 1) if m[field]}
            assert matched[metric] == actual, (doc, metric)
            counts[metric] += len(actual)
    verdicts = Counter(r["current_verdict"] for r in diffs if r["after"])
    print(f"{len(first)} articles, {len(marks)} marks, {sum(verdicts.values())} findings")
    print(dict(counts), dict(verdicts))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
