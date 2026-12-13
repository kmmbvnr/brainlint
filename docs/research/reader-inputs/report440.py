"""Tables for the reader input study, including topic exclusions and every resource denominator."""

import json
from collections import Counter, defaultdict

from score440 import ARMS, HERE, SEEDS, entries, first, measure, paired


def table(title, header, rows):
    print(f"\n### {title}\n")
    print("| " + header.replace("/", " | ") + " |")
    print("|" + "---|" * (header.count("/") + 1))
    for row in rows:
        assert len(row) == header.count("/") + 1
        print("| " + " | ".join(map(str, row)) + " |")


def ratio(x, y):
    return round(x / y, 4) if y else "—"


def render():
    metrics = json.loads((HERE / "raw/metrics.json").read_text())
    votes = {s: json.loads((HERE / f"edits-{s}.json").read_text()) for s in SEEDS}
    excluded = {(c["rule"], c["topic"]) for c, t, a, b in first() if t != a or t != b}
    detail = defaultdict(Counter)
    for c, a, _k, data in entries():
        if c["gap"]:
            detail[c["rule"], a, c["topic"]].update(measure(c, data, votes))
    print("# Input comparisons")
    print("""
Each rule has 24 positive readings and 72 controls per arm, three runs
per case. Pre is an exact incremental candidate. Hit is exact after
verification. Good requires both reviewers to accept the edit. Upper
includes disputed exact hits. Stable includes unanimous silence. Harm
and pending cover every delivered proposal, even on a different label.
Cost and elapsed worker seconds per success include all controls.
First reports mean delivered rank among successes. Earlier counts
confirmed harms preceding a first success. Silence is on positives.
""")
    for rule in ("LOD002", "LOD003"):
        print("##", rule)

        def group(arm, s, rule=rule):
            return Counter(metrics["groups"]["|".join([rule, arm, s])])

        rows = []
        controls = []
        slices = []
        for arm in ARMS:
            r = group(arm, "all")
            p = group(arm, "positive")
            n = p["useful"]
            rows.append(
                [
                    arm,
                    p["incremental"] if not arm.startswith("gpt") else "—",
                    p["target"],
                    n,
                    p["possible"],
                    p["silent"],
                    r["emitted"],
                    r["label_count"],
                    ratio(n, r["label_count"]),
                    ratio(n, r["emitted"]),
                    r["harm"],
                    r["label_harm"],
                    r["pending"],
                    r["minority"],
                    ratio(p["rank"], n),
                    p["prior_harm"],
                    r["stable"],
                    r["failed"],
                ]
            )
            controls.append(
                [
                    arm,
                    *[
                        f"{v['alert']}/{v['n']}"
                        for s in ("clear", "known-missing", "known-early", "settled", "disputed")
                        for v in [group(arm, s)]
                    ],
                    round(r["usd"], 5),
                    ratio(r["seconds"], r["n"]),
                    ratio(r["usd"], n),
                    ratio(r["seconds"], n),
                ]
            )
            for label in ("en", "ru", "MDN", "Kubernetes", "run0", "run1", "run2"):
                q = group(arm, label + "-positive")
                neg = Counter()
                for s in ["clear", "known-missing", "known-early"]:
                    neg.update(group(arm, label + "-" + s))
                slices.append(
                    [
                        arm,
                        label,
                        q["target"],
                        q["useful"],
                        q["n"],
                        neg["alert"],
                        neg["n"],
                        q["emitted"] + neg["emitted"],
                        q["harm"] + neg["harm"],
                    ]
                )
        table(
            "Author utility",
            "Arm/Pre/Hit/Good/Upper/Silence/All edits/Label edits/Label precision/"
            "All precision/Harm/Label harm/Pending/Minority harm/First/Earlier/Stable of 32/Failed",
            rows,
        )
        table(
            "Controls with any matching label and resources",
            "Arm/Supplied/Informed/Both/Settled/Disputed/USD/Mean s/USD per good/Sec per good",
            controls,
        )
        table(
            "Overlapping slices",
            "Arm/Slice/Hit/Good/Positive/Control alert/Controls/All edits/Harm",
            slices,
        )
        rows = []
        for key, v in metrics["comparisons"].items():
            kind, a, b, subset, metric = key.split("|")
            if rule != kind or subset not in ("positive", "known-missing", "clear"):
                continue
            rows.append(
                [
                    a,
                    b,
                    subset,
                    metric,
                    round(v["mean"] * 100, 1),
                    round(v["lo"] * 100, 1),
                    round(v["hi"] * 100, 1),
                    f"{v['wins']}/{v['ties']}/{v['losses']}",
                    round(v["sign_p"], 4),
                ]
            )
        table(
            "Paired percentage points, A minus B",
            "A/B/Case/Endpoint/Mean/Low/High/Positive–tie–negative/Sign p",
            rows,
        )
        diffs = defaultdict(list)
        rows = []
        for c, _, _, _ in first():
            if not c["gap"] or c["rule"] != rule:
                continue
            topic = c["topic"]
            keep = (rule, topic) not in excluded
            values = [detail[rule, a, topic]["useful"] for a in ARMS]
            rows.append([topic, c["lang"], keep, *values])
            if keep:
                diffs[c["lang"]].append((values[0] - values[1]) / 3)
        table("Positive useful hits out of three", "Topic/Language/Keep/" + "/".join(ARMS), rows)
        v = paired(diffs)
        print(
            f"\nCLI minus reset, settled successes on {v['topics']} retained topics "
            f"{100 * v['mean']:.1f} points "
            f"({100 * v['lo']:.1f} to {100 * v['hi']:.1f}). Below minimum.\n"
        )
    print("""Utility precision credits only one exact useful finding per positive.
Control counts overlap across columns. In paired comparisons useful
assigns disputes against A and possible assigns them in favor of A.
Target and incremental count only line three. Positive signs on controls
mean more alerts. Intervals are stratified 95% topic bootstraps. The
full metrics also contain the known-early comparisons.""")


if __name__ == "__main__":
    render()
