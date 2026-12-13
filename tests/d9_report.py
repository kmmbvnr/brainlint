"""Descriptive D9 coverage. Never used for rewriting the regression baseline."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from tests.editorial_score import Mark, score


def protected_lines(evidence):
    """Read the leading line references only, ignoring historical verdicts."""
    lines = set()
    for part in evidence.split(".", 1)[0].removeprefix("L").split(", "):
        bounds = part.split("–")
        lines.update(range(int(bounds[0]), int(bounds[-1]) + 1))
    return lines


class Coverage:
    def __init__(self):
        manifest = yaml.safe_load(Path("corpus/ai-docs/manifest.yaml").read_bytes())
        self.metadata = {row["file"]: row for row in manifest["documents"]}
        with Path("qa/reports/d9-replay/first-and-keeps.csv").open() as stream:
            self.keeps = {row["document"]: row["keep_evidence"] for row in csv.DictReader(stream)}
        self.rules = defaultdict(Counter)
        self.groups = defaultdict(Counter)
        self.documents = []

    def add(self, document, warnings, rules, enabled, matched, fallback):
        name = Path(document["document"]).stem
        meta = self.metadata[document["document"]]
        marks = document["marks"]
        selected = [Mark(m["line"], m["rule"]) for m in marks if m["rule"] in enabled]
        review = score({name: selected}, {name: {"diagnostics": warnings}})
        assert not review["invalid"]
        assert len(matched["joint"]) <= review["rule_precision"]["numerator"]

        protected = protected_lines(self.keeps[name])
        touched = sum(
            any(w["line"] <= line <= w["end_line"] for line in protected) for w in warnings
        )
        for rule in rules:
            self.rules[rule]["enabled"] += rule in enabled
        for i, m in enumerate(marks, 1):
            row = self.rules[m["rule"]]
            row["marks"] += 1
            row["eligible"] += m["rule"] in enabled
            for k in ("rule_line", "overlap", "joint"):
                row[k] += i in matched[k]
        for n, w in enumerate(warnings, 1):
            row = self.rules[w["rule_id"]]
            row["warnings"] += 1
            row["fallback"] += n in fallback
        counts = Counter(
            docs=1,
            marks=len(marks),
            eligible=len(selected),
            joint=len(matched["joint"]),
            warnings=len(warnings),
            fallback=len(fallback),
            protected=touched,
            unjudged=review["unjudged"],
        )
        for group in ("Total", meta["kind"], meta["language"]):
            self.groups[group].update(counts)
        first = min(matched["joint"].values(), default=None)
        location = f"{first} (L{warnings[first - 1]['line']})" if first else "—"
        keep = self.keeps[name].split(".", 1)[0]
        self.documents.append(
            f"| {name} | {len(warnings)} | {location} | unknown | {keep} | {touched} |"
        )

    def render(self, label):
        total = self.groups["Total"]
        joint = total["joint"]
        unmatched = total["warnings"] - joint
        untyped = self.rules.get("none", Counter())["marks"]
        disabled = total["marks"] - total["eligible"] - untyped
        lines = [
            "",
            f"#### {label} D9 coverage",
            "",
            "Joint matches require one enabled rule, line and anchored quote on the same warning. "
            f"{joint}/{total['eligible']} eligible marks matched. "
            f"Excluded marks include {disabled} for disabled rules and {untyped} without a rule.",
            f"{unmatched} unmatched warnings remain unjudged. "
            f"All {total['unjudged']} warnings lack independent advice ratings in this replay.",
            "Volume alone cannot establish usefulness or false alarms.",
            "",
            "| Rule | Enabled docs | Marks | Eligible | Rule + line "
            "| Overlap | Joint | Warnings | Fallback |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for rule, r in sorted(self.rules.items()):
            lines.append(
                f"| {rule} | {r['enabled']} | {r['marks']} | {r['eligible']} | "
                f"{r['rule_line']} | {r['overlap']} | {r['joint']} | "
                f"{r['warnings']} | {r['fallback']} |"
            )
        lines.extend(
            [
                "",
                "Overlap is grouped by marked rule and may cross rules. "
                "Fallback uses the first source line without anchored evidence. "
                "Disabled and untyped marks are ineligible. Zero marks give no recall evidence.",
                "",
                "| Group | Docs | Marks | Eligible | Joint | Warnings | Fallback | Keep hits |",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for group, r in sorted(self.groups.items()):
            lines.append(
                f"| {group} | {r['docs']} | {r['marks']} | {r['eligible']} | "
                f"{r['joint']} | {r['warnings']} | {r['fallback']} | {r['protected']} |"
            )
        lines.extend(
            [
                "",
                "First joint gives the warning number in output order and source line. "
                "Keep hits count warnings touching a keep range, regardless of advice.",
                "",
                "| Document | Warnings | First joint | First useful | Keep | Keep hits |",
                "|---|---:|---|---|---|---:|",
                *sorted(self.documents),
                "",
            ]
        )
        return lines
