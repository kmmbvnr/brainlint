"""Run the hard golden windows and D9 CLI replay from the repository root."""

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import yaml

from tests.golden_runner import PRIORITY, ROOT, evaluate

D9 = Path("qa/reports/d9-replay")
sys.path.insert(0, str(D9.resolve()))
sys.path.insert(0, str((D9.parent / "d9-evaluation").resolve()))
from replay import BUNDLE_SHA, REFERENCE, run  # noqa: E402
from score import CORPUS, measure  # noqa: E402

BASELINE = Path("qa/baseline/quality.json")


def d9_metrics():
    with (D9 / "marks.csv").open() as stream:
        marks = defaultdict(list)
        for row in csv.DictReader(stream):
            marks[row["document"]].append(row)
    counts = dict(exact=0, overlaps=0, warnings=0)
    bundle = REFERENCE / "runtime.tar.gz"
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == BUNDLE_SHA
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(bundle) as archive:
            archive.extractall(root, filter="data")
        manifest = json.loads((root / "manifest.json").read_bytes())
        assert len(marks) == len(manifest) == 12
        assert sum(len(rows) for rows in marks.values()) == 34
        assert sum(r["rule"] != "none" for rows in marks.values() for r in rows) == 32
        replay = partial(run, root=root, environment=os.environ, version="working", result_dir=root)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for name, warnings in pool.map(replay, manifest):
                document = yaml.safe_load((CORPUS / "annotations" / f"{name}.yaml").read_bytes())
                for index, (row, mark) in enumerate(
                    zip(marks[name], document["marks"], strict=True), 1
                ):
                    assert (index, mark["line"], mark["rule"], mark["question"]) == (
                        int(row["mark"]),
                        int(row["line"]),
                        row["rule"],
                        row["reader_question"],
                    )
                matched, _ = measure(document, warnings, [])
                counts["exact"] += len(matched["rule_line"])
                counts["overlaps"] += len(matched["overlap"])
                counts["warnings"] += len(warnings)
    return counts


def regressions(previous, current):
    failures = []
    for rule in sorted(previous["golden"].keys() | current["golden"].keys()):
        old = previous["golden"].get(rule)
        new = current["golden"].get(rule)
        if old is None or new is None:
            failures.append(f"{rule}: changed rule inventory")
        elif new["hits"] < old["hits"] or new["false_positives"] > old["false_positives"]:
            failures.append(f"{rule}: {old} → {new}")
    for metric in ("exact", "overlaps"):
        if current["d9"][metric] < previous["d9"][metric]:
            failures.append(f"D9 {metric}: {previous['d9'][metric]} → {current['d9'][metric]}")
    return failures


def baseline_policy(current):
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return []
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    pr = event["pull_request"]
    diff = subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
            pr["base"]["sha"] + "..." + pr["head"]["sha"],
            "--",
            str(BASELINE),
        ]
    )
    if diff.returncode == 0:
        return []
    if diff.returncode != 1:
        diff.check_returncode()
    if current != json.loads(BASELINE.read_bytes()):
        return ["The changed baseline must match the measured scores."]
    if not re.search(r"(?im)^Quality baseline reason:[ \t]*\S[^\n]*", pr["body"] or ""):
        return ["Describe the baseline change in the PR body under 'Quality baseline reason:'."]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-baseline", action="store_true")
    args = parser.parse_args()
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ["BRAINLINT_OFFLINE"] = "1"
    cases = sorted((ROOT / "golden").glob("*.yaml"))
    assert len(cases) == 30
    totals = evaluate(cases)
    golden = {
        rule: dict(
            hits=totals[rule]["hit"],
            misses=totals[rule]["miss"],
            false_positives=totals[rule]["FP"],
        )
        for rule in sorted(set(PRIORITY) | totals.keys())
    }
    d9 = d9_metrics()
    current = {"golden": golden, "d9": d9}
    if args.write_baseline:
        BASELINE.write_text(json.dumps(current, indent=2) + "\n")
    failures = regressions(json.loads(BASELINE.read_bytes()), current) + baseline_policy(current)
    lines = [
        "### Golden hard windows (30 cases)",
        "",
        "| Rule | Hits | Misses | False positives |",
        "|---|---:|---:|---:|",
    ]
    for rule, row in golden.items():
        lines.append(f"| {rule} | {row['hits']} | {row['misses']} | {row['false_positives']} |")
    lines.extend(
        [
            "",
            f"D9 (12 documents): {d9['exact']}/32 exact rule + line, "
            f"{d9['overlaps']}/34 evidence overlaps, {d9['warnings']} warnings.",
            *failures,
        ]
    )
    summary = "\n".join(lines) + "\n"
    print(summary)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a") as stream:
            stream.write(summary)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
