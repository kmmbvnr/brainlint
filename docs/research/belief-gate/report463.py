"""Render descriptive statistics and paired topic differences."""

import json
import random
from collections import Counter, defaultdict
from statistics import mean

from run463 import HERE


def outcomes(r, arm):
    c = r["case"]
    old = set(map(str, r["old"]))
    new = set(r["new"])
    ids = {"base": old, "lower": new, "extra": new - old}[arm]
    labels = [r["labels"][i] for i in ids]
    k = Counter(x[0] for x in labels)
    k.update(
        n=1,
        alerts=len(ids),
        control=int(not c["gap"] and bool(ids)),
        target="2" in ids,
        wide=sum(x[0] == "harm" and x[1] for x in labels),
        ask=sum(x[0] == "harm" and x[1] and x[2] for x in labels),
    )
    if c["gap"] and "2" in ids:
        k.update(
            hit=r["labels"]["2"][0] == "good", upper=r["labels"]["2"][0] in ("good", "pending")
        )
    return k


def interval(rows, key):
    vals = defaultdict(lambda: defaultdict(list))
    for r in rows:
        c = r["case"]
        vals[c["lang"]][c["topic"]].append(outcomes(r, "lower")[key] - outcomes(r, "base")[key])
    groups = [[mean(v) for v in group.values()] for group in vals.values()]
    values = [v for g in groups for v in g]
    rng = random.Random(439)
    boot = sorted(
        sum(sum(rng.choices(g, k=len(g))) for g in groups) / len(values) for _ in range(10000)
    )
    return [round(100 * x, 1) for x in (mean(values), boot[249], boot[9749])] + [
        sum(x > 0 for x in values),
        sum(x < 0 for x in values),
    ]


def table(columns, rows):
    print("\n| " + " | ".join(columns.split()) + " |")
    print("|" + "---|" * len(columns.split()))
    for row in rows:
        assert len(row) == len(columns.split())
        print("| " + " | ".join(map(str, row)) + " |")


def render(data):
    print("# Paired verification\n\n## Line two, 12 readings per language and condition")
    traces = []
    actions = []
    intervals = []
    for lang in ("en", "ru", "both"):
        rows = [r for r in data if lang in ("both", r["case"]["lang"])]
        if lang != "both":
            for mode in ("missing", "early", "late", "consistent", "neutral"):
                part = [r for r in rows if r["case"]["variant"] == mode]
                traces.append(
                    [
                        lang,
                        mode,
                        sum(r["active"] for r in part),
                        sum(r["access"] for r in part),
                        sum("2" in r["gates"] for r in part),
                        len({r["case"]["topic"] for r in part if "2" in r["gates"]}),
                        *[sum(outcomes(r, a)["target"] for r in part) for a in ("base", "lower")],
                    ]
                )
        for group in ("gap", "control", "all"):
            part = [r for r in rows if group == "all" or r["case"]["gap"] == (group == "gap")]
            if group != "all":
                for arm in ("base", "extra", "lower"):
                    counts = sum((outcomes(r, arm) for r in part), Counter())
                    actions.append([lang, group, arm, *[counts[key] for key in fields.split()]])
            for key in {
                "gap": ["hit", "upper"],
                "control": ["control"],
                "all": ["harm", "unnecessary"],
            }[group]:
                intervals.append([lang, key, *interval(part, key)])
    table("Lang Mode Active Access Gate Topics Base Lower", traces)
    print("\n## All lines")
    table("Lang Group Arm " + fields, actions)
    print("\n## Lower minus base per 100 readings")
    table("Lang Metric Mean Low High Higher Lower", intervals)
    print("\n## Blocker scores for delivered actions")
    scores = defaultdict(list)
    for r in data:
        for i, label in r["labels"].items():
            scores["base" if int(i) in r["old"] else "extra", label[0]].append(
                r["gates"][i]["genuine_blocker"]
            )
    table(
        "Arm Label N Scores",
        [[a, k, len(v), ", ".join(map(str, sorted(v)))] for (a, k), v in sorted(scores.items())],
    )
    print("\n## Controls across all three lines")
    controls = [r for r in data if not r["case"]["gap"]]
    print(sum(bool(r["gates"]) for r in controls), "readings reaching verification")
    table(
        "Case Run Line Blocker Unaddressed Unresolved",
        [
            [
                r["case"]["case"],
                r["k"],
                i,
                v["genuine_blocker"],
                v["not_already_addressed"],
                v.get("not_resolved_immediately", "—"),
            ]
            for r in controls
            for i, v in r["gates"].items()
            if 0.30 <= v["genuine_blocker"] < 0.50
        ],
    )
    print("\nWorker seconds", round(sum(r["seconds"] for r in data), 2))


fields = "n alerts target hit upper good harm unnecessary pending other wide ask control"

if __name__ == "__main__":
    render(json.loads((HERE / "raw/paired.json").read_text()))
