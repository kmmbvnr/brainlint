"""Offline evaluation. Each case ID identifies one document variant and one reader."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Mark:
    line: int
    rule: str


@dataclass(frozen=True)
class Review:
    """Independent verdict on one finding. Use no review for unresolved judgments."""

    reason_correct: bool
    edit_helpful: bool
    harmful: bool
    mark_index: int | None = None

    def __post_init__(self):
        if any(type(v) is not bool for v in (self.reason_correct, self.edit_helpful, self.harmful)):
            raise ValueError("Unresolved verdicts must remain unjudged")

    @property
    def useful(self):
        return self.reason_correct and self.edit_helpful and not self.harmful


def parse(row):
    """Normalize a reader's CLI diagnostics or standalone response. Zero means abstain."""
    if not isinstance(row, dict) or row.get("abstained_error") or row.get("error"):
        return None
    cli = "diagnostics" in row
    items = row["diagnostics"] if cli else [row]
    if not isinstance(items, list):
        return None
    findings = []
    for item in items:
        if not isinstance(item, dict):
            return None
        line = item.get("line")
        rule = item.get("rule_id") if cli else item.get("rule")
        if type(line) is not int or line < int(cli):
            return None
        if (cli or rule is not None) and (not isinstance(rule, str) or not rule.strip()):
            return None
        if line:
            findings.append((line, rule))
        elif rule or item.get("edit") or item.get("reason"):
            return None
    return findings


def ratio(n, d):
    return {"numerator": n, "denominator": d, "value": n / d if d else None}


def score(
    key: Mapping[str, Sequence[Mark]],
    rows: Mapping[str, dict],
    reviews: Mapping[tuple[str, int], Review] | None = None,
):
    """Count within each reader. Reviews are keyed by (case, zero-based finding index)."""
    if extra := rows.keys() - key.keys():
        raise ValueError(f"Unexpected cases: {extra}")
    remaining = dict(reviews or {})
    missing = invalid = silent = emitted = positives = locations = exact = typed = 0
    judged = reasons = edits = harmful = useful = useful_hits = 0
    for case, marks in key.items():
        if case not in rows:
            missing += 1
            continue
        findings = parse(rows[case])
        if findings is None:
            invalid += 1
            continue
        silent += not findings
        emitted += len(findings)
        positives += len(marks)
        expected = Counter((m.line, m.rule) for m in marks)
        by_line = Counter(m.line for m in marks)
        # Multiset intersections cap both sides, including repeated marks on one line.
        locations += (Counter(line for line, _ in findings) & by_line).total()
        exact += (Counter(findings) & expected).total()
        resolved = set()
        for index, (line, rule) in enumerate(findings):
            typed += rule is not None
            review = remaining.pop((case, index), None)
            if review is None:
                continue
            judged += 1
            reasons += review.reason_correct
            edits += review.edit_helpful
            harmful += review.harmful
            target = review.mark_index
            if target is not None:
                if type(target) is not int or not 0 <= target < len(marks):
                    raise ValueError(f"Unknown mark in {case}")
                if marks[target].line != line:
                    raise ValueError(f"Review refers to another line in {case}")
            if review.useful and target not in resolved:
                useful += 1
                if target is not None:
                    resolved.add(target)
        useful_hits += len(resolved)
    if remaining:
        raise ValueError(f"Unmatched reviews: {list(remaining)}")
    return {
        "cases": len(key),
        "missing": missing,
        "invalid": invalid,
        "abstentions": silent,
        "all_marks": sum(map(len, key.values())),
        "emitted": emitted,
        "untyped": emitted - typed,
        "location_precision": ratio(locations, emitted),
        "location_recall": ratio(locations, positives),
        "rule_precision": ratio(exact, typed),
        "rule_recall": ratio(exact, positives) if typed == emitted else None,
        "unjudged": emitted - judged,
        "reason_correct": ratio(reasons, judged),
        "edit_helpful": ratio(edits, judged),
        "harmful": ratio(harmful, judged),
        "helpful_share": ratio(useful, judged),
        "useful_recall": ratio(useful_hits, positives) if judged == emitted else None,
    }
