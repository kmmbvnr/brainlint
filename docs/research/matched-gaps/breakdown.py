"""Separate confirmed failures, unassessed outputs and complete matched groups."""

import statistics
from collections import defaultdict

from tests.editorial_score import ratio


def groups(cases, run, votes, evaluate):
    by_topic = defaultdict(list)
    for c in cases:
        by_topic[c["topic"]].append(c)
    out = {}
    for topic, items in by_topic.items():
        failures = []
        unknown = []
        action_failures = []
        for c in items:
            row = run.get(c["case"])
            result = evaluate(c, row, votes)
            if result is None:
                unknown.append(c["case"])
                continue
            findings = row["findings"]
            if c["uncertain"]:
                # A warning at the guess or use may be appropriate. Neither
                # accept an unsupported claim nor demand an invented premise.
                if result["harmful"]:
                    failures.append(c["case"])
                elif result["pending"]:
                    unknown.append(c["case"])
                elif (
                    c["gap"]
                    and not any(
                        f["line"] in (c["focus"] - 1, c["focus"]) and review.useful
                        for f, review in zip(findings, result["checks"], strict=True)
                    )
                ) or (not c["gap"] and findings and not all(r.useful for r in result["checks"])):
                    failures.append(c["case"])
                continue
            if result["complete"] is False:
                failures.append(c["case"])
                action_failures.append(c["case"])
            elif result["complete"] is None or result["pending"]:
                unknown.append(c["case"])
        verdict = "fail" if failures else "unknown" if unknown else "pass"
        out[topic] = dict(
            verdict=verdict,
            failed=failures,
            unresolved=unknown,
            definite_variant_failures=action_failures,
        )
    return out


def stability(cases, passes):
    emitted = []
    for run in passes:
        flags = set()
        for c in cases:
            row = run.get(c["case"])
            if row is None or row.get("error"):
                return None
            flags.update((c["case"], f["rule"], f["line"]) for f in row["findings"])
        emitted.append(flags)
    return ratio(len(set.intersection(*emitted)), len(set.union(*emitted)))


def variation(rows):
    out = {}
    for name in ("rule_recall", "useful_recall", "helpful_share", "harmful"):
        metrics = [r["summary"][name] for r in rows]
        valid = all(not (r["summary"]["invalid"] or r["summary"]["missing"]) for r in rows)
        if name != "rule_recall" and any(r["summary"]["unjudged"] for r in rows):
            continue
        if valid and all(m and m["value"] is not None for m in metrics):
            values = [m["value"] for m in metrics]
            out[name] = dict(
                mean=statistics.mean(values),
                sd=statistics.stdev(values),
                minimum=min(values),
                maximum=max(values),
            )
    return out
