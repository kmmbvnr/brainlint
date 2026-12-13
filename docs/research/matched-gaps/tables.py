"""Reproduce the comparison tables from a verified raw matrix and both ballots."""

import json
from collections import Counter
from statistics import mean, stdev

from actions import SEEDS, pack, ratings, records
from panel import HERE, readings
from run import ARMS
from score_matched import paired, report, result


def table(title, columns, rows):
    print(f"\n### {title}\n")
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|" * len(columns))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")


def counts(rows, metric):
    return sum(r["counts"].get(metric, 0) for r in rows)


def fraction(n, d):
    return f"{n}/{d}" if d else "—"


def interval(rows):
    values = [r["recall_bounds"] for r in rows]
    lo, hi, n = (sum(r[k] for r in values) for k in ("lower_hits", "upper_hits", "opportunities"))
    return fraction(lo if lo == hi else f"{lo}–{hi}", n)


def matched(cases, runs, votes, challenger):
    # Worst and best possible differences in each topic. Each reading
    # contributes at most one target credit even under full disagreement.
    bounds = [{"en": [], "ru": []} for _ in range(2)]
    for c in cases:
        if not c["primary"]:
            continue
        arms = []
        for arm in (challenger, "cli"):
            totals = [0, 0]
            for k in range(3):
                data = runs[arm, k, c["case"]]
                r = result(c, data, votes)
                totals[0] += bool(r["hits"])
                totals[1] += bool(r["hits"]) or any(
                    data["findings"][i]["line"] == c["first"] for i in r["pending"]
                )
            arms.append(totals)
        for i, side in enumerate(bounds):
            side[c["lang"]].append((arms[0][i] - arms[1][1 - i]) / 3)
    return bounds


def percent(x):
    return f"{100 * x:.1f}"


def contrasts(rule, cases, runs, votes):
    rows = []
    for arm in ARMS[1:]:
        lower, upper = matched(cases, runs, votes, arm)
        for label, bound in (
            [("resolved", lower)] if lower == upper else [("lower", lower), ("upper", upper)]
        ):
            stats = paired(bound)
            rows.append(
                [
                    arm,
                    label,
                    percent(mean(bound["en"])),
                    percent(mean(bound["ru"])),
                    percent(stats["mean"]),
                    f"{percent(stats['lo'])} to {percent(stats['hi'])}",
                    f"{stats['wins']}/{stats['ties']}/{stats['losses']}",
                    f"{stats['sign_p']:.4g}",
                ]
            )
    table(
        f"{rule} primary gain over CLI in percentage points",
        ["Arm", "Assumption", "EN", "RU", "Overall", "Paired 95%", "W/T/L", "Sign p"],
        rows,
    )


def compare(rule, data):
    rows = []
    for arm in ARMS:
        d = data[arm]
        all_runs = d["all"]
        for part in (
            "primary",
            "en",
            "ru",
            "missing",
            "early",
            "irrelevant",
            "late",
            "preview",
            "guess",
            "certain",
            "sensitivity",
        ):
            sub = d[part]
            exact = sum(r["summary"]["rule_recall"]["numerator"] for r in sub)
            marks = sum(r["summary"]["all_marks"] for r in sub)
            rows.append(
                [
                    arm,
                    part,
                    interval(sub),
                    fraction(exact, marks),
                    counts(sub, "silent_misses"),
                    fraction(counts(sub, "alerts_on_controls"), counts(sub, "controls")),
                    fraction(counts(sub, "expert_alerts"), counts(sub, "expert_controls")),
                ]
            )
    table(
        f"{rule} reading counts over three runs",
        [
            "Arm",
            "Slice",
            "Useful hits",
            "Exact rule",
            "Silent misses",
            "Alerts on controls",
            "On expert controls",
        ],
        rows,
    )
    rows = []
    for arm in ARMS:
        d = data[arm]
        all_runs = d["all"]
        for k, r in enumerate(all_runs):
            s = r["summary"]
            outcomes = Counter(x["verdict"] for x in d["groups"][k].values())
            rows.append(
                [
                    arm,
                    k + 1,
                    interval([d["primary"][k]]),
                    s["emitted"],
                    r["reviewed_topics"],
                    fraction(s["helpful_share"]["numerator"], s["helpful_share"]["denominator"]),
                    s["unjudged"],
                    s["harmful"]["numerator"],
                    r["counts"].get("minority_harm", 0),
                    f"{outcomes['pass']}/{outcomes['fail']}/{outcomes['unknown']}",
                ]
            )
    table(
        f"{rule} action review across all variants",
        [
            "Arm",
            "Run",
            "Primary",
            "Emitted",
            "Reviewed topics",
            "Useful/judged",
            "Unresolved",
            "Harm",
            "Dissent on harm",
            "Groups pass/fail/open",
        ],
        rows,
    )
    rows = []
    for arm in ARMS:
        d = data[arm]
        all_runs = d["all"]
        stability = d["stability"]
        cost = counts(all_runs, "cost_upper_usd")
        times = [r["mean_latency_s"] for r in all_runs]
        ranks = [rank for r in all_runs for rank in r["first_ranks"]]
        primary = [r["recall_bounds"] for r in d["primary"]]
        sd = [
            percent(stdev(x[field] / x["opportunities"] for x in primary))
            for field in ("lower_hits", "upper_hits")
        ]
        rows.append(
            [
                arm,
                " / ".join(sd),
                fraction(stability["numerator"], stability["denominator"]),
                f"{mean(times):.2f}",
                f"{cost:.4f}",
                f"{cost / len(ranks):.4f}" if ranks else "—",
                fraction(ranks.count(1), len(ranks)),
                counts(all_runs, "prior_harm"),
            ]
        )
    table(
        f"{rule} stability and resource use",
        [
            "Arm",
            "Primary SD low/high (pp)",
            "Stable/ever",
            "Mean s",
            "USD upper",
            "USD per confirmed hit",
            "First rank one",
            "Prior harms",
        ],
        rows,
    )


def by_label(rule, cases, runs, votes):
    rows = []
    for arm in ARMS:
        counts = Counter()
        labels = {rule}
        controls = 0
        for c in cases:
            for k in range(3):
                row = runs[arm, k, c["case"]]
                verdict = result(c, row, votes)
                alerted = set()
                target = set()
                for f, v in zip(row["findings"], verdict["checks"], strict=True):
                    label = f["rule"]
                    labels.add(label)
                    alerted.add(label)
                    metric = (
                        "open"
                        if v is None
                        else "harm"
                        if v.harmful
                        else "useful"
                        if v.useful
                        else "other"
                    )
                    counts[label, metric] += 1
                    if c["primary"] and f["line"] == c["first"]:
                        target.add(label)
                if not c["gap"] and not c["uncertain"]:
                    controls += 1
                    for label in alerted:
                        counts[label, "alert"] += 1
                for label in target:
                    counts[label, "hit"] += 1
        for label in sorted(labels):
            totals = [counts[label, key] for key in ("useful", "other", "open", "harm")]
            rows.append(
                [
                    arm,
                    label,
                    fraction(counts[label, "hit"], 24),
                    fraction(counts[label, "alert"], controls),
                    sum(totals),
                    *totals,
                ]
            )
    table(
        f"{rule} topics by emitted label (exploratory)",
        [
            "Arm",
            "Label",
            "Primary line",
            "Control readings",
            "Findings",
            "Useful",
            "Other",
            "Open",
            "Harm",
        ],
        rows,
    )


def main():
    folder = HERE / "raw"
    votes = {
        s: ratings(json.loads((HERE / f"ratings-{s}.json").read_text()), pack(folder, s))
        for s in SEEDS
    }
    runs = {(arm, k, c["case"]): row for _, c, arm, k, row in records(folder)}
    if len(runs) != 3456 or any(x.get("error") for x in runs.values()):
        raise ValueError("Cannot report complete-panel comparisons")
    data = report(folder, votes)
    print("# Matched readings by rule")
    print("""
Sections group readings by the topic key. All metrics except exact rule
matches and the explicit label breakdown include other warning labels.
The label breakdown was requested after seeing results. It counts each label
once per reading for primary lines and controls. A reading can have multiple
labels. Its four judgment columns count individual votes agreed by both
judges or open disagreements, before the main scorer caps duplicate credit.

These are repeated readings. Only eight topics per rule are independent.
Primary counts use one designated reader per topic per run. EN and RU exclude
conjectures. Sensitivity also excludes the two disputed English LOD002 topics.
A dash means no denominator. Control alerts measure departures from expected
silence. They require review before being called harmful. Useful hits require
a reviewed repair at the keyed line. Exact rule matching is a separate test.

Each range assigns unresolved target repairs first zero then one credit per
reading. For paired differences the lower case favors CLI, the upper case
favors its comparator. Intervals and sign tests conditional on either extreme
are sensitivity analyses. They cannot resolve a disagreement. Helpful share
uses judged findings only. SD uses three passes. First rank and cost per hit
use confirmed target repairs. Cost ignores cache discounts.""")
    for rule in ("LOD002", "LOD003"):
        cases = [c for c in readings() if c["rule"] == rule]
        by_label(rule, cases, runs, votes)
        contrasts(rule, cases, runs, votes)
        compare(rule, data[rule])


if __name__ == "__main__":
    main()
