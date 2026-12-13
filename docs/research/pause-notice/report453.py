"""Report alerts anywhere, alongside location-specific benefit and the marginal cost."""

import json
import random
from collections import Counter, defaultdict
from statistics import mean

from panel453 import RULES
from score453 import HERE, blind, first, jobs, measure, ratings


def table(cols, data):
    print("\n| " + " | ".join(cols.split()) + " |")
    print("|" + "---|" * len(cols.split()))
    for row in data:
        assert len(row) == len(cols.split())
        print("| " + " | ".join(map(str, row)) + " |")


def interval(values):
    rng = random.Random(453)
    draws = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(10000))
    return f"{mean(values):.2f} [{draws[249]:.2f}, {draws[9749]:.2f}]"


def render(folder, root=HERE):
    votes = ratings(folder, root)
    initial = first()
    groups = defaultdict(Counter)
    docs = defaultdict(Counter)
    delivered = defaultdict(Counter)
    stable = defaultdict(list)
    for name, c, _, k in jobs():
        r = json.loads((folder / f"{name}.json").read_text())
        v = measure(c, r, votes)
        rule = c["rule"]
        if rule == "LOD002" and int(c["topic"]) < 8:
            rule = "procedural"
        lang = c["lang"]
        for group in ("all", c["variant"], "gap" if c["gap"] else "control", f"run{k}"):
            groups[rule, lang, group].update(v)
        if initial[blind(c)] == [2, 2] and c["gap"]:
            groups[rule, lang, "agreed"].update(v)
        docs[rule, lang, c["topic"]].update(v)
        stable[c["case"]].append(bool(v["hit"]))
        for f in r["notes"]:
            unit = measure(c, dict(r, notes=[f]), votes)
            delivered[f["rule"], lang].update(unit)
    print("# Optional notice measurements")
    rows = []
    stats = []
    resources = []
    types = []
    for rule in [*RULES, "procedural"]:
        for lang in ("en", "ru"):
            doc = [v for (a, b, _), v in docs.items() if (a, b) == (rule, lang)]
            assert len(doc) == 4 and all(v["n"] == 18 for v in doc)
            v = groups[rule, lang, "all"]
            g = groups[rule, lang, "gap"]
            ctrl = groups[rule, lang, "control"]
            agreed = groups[rule, lang, "agreed"]
            rows.append(
                [
                    rule,
                    lang,
                    g["hit"],
                    g["useful"],
                    agreed["useful"],
                    agreed["n"],
                    ctrl["alerts"],
                    v["alerts"],
                    v["moves"],
                    v["good"],
                    v["unnecessary"],
                    v["harm"],
                    v["pending"],
                ]
            )
            stats.append(
                [
                    rule,
                    lang,
                    *[
                        interval([d[key] * 100 / den for d in doc])
                        for key, den in [
                            ("useful", 6),
                            ("alerts", 90),
                            ("good", 90),
                            ("unnecessary", 90),
                            ("harm", 90),
                        ]
                    ],
                ]
            )
            resources.append(
                [
                    rule,
                    lang,
                    v["calls"],
                    round(v["usd"], 6),
                    round(v["extra_usd"], 6),
                    round(v["seconds"], 2),
                    round(v["extra_sec"], 2),
                    interval([d["extra_sec"] * 1000 / 18 for d in doc]),
                ]
            )
            for mode in (
                "one",
                "two",
                "early",
                "intro",
                "question",
                "clean",
                "run0",
                "run1",
                "run2",
            ):
                u = groups[rule, lang, mode]
                types.append(
                    [rule, lang, mode, u["n"], u["alerts"], u["hit"], u["useful"], u["harm"]]
                )
    print("\n## Target rule, 24 gaps and 48 controls per row")
    table(
        "Rule Lang Exact Useful Joint AgreedN Controls Alerts Moves Good Unneeded Harm Pending",
        rows,
    )
    print("\n## Useful recall percent and rates per 100 sentences, with paired 95% intervals")
    table("Rule Lang Recall All Good Unneeded Harm", stats)
    print("\n## Added requests and measured worker totals")
    table("Rule Lang Added TotalUSD AddedUSD Seconds AddedSec AddedMsPerReading", resources)
    print("\n## Delivered label, including other target families and procedural passages")
    table(
        "Rule Lang Alerts Moves Good Unneeded Harm Pending",
        [
            [a, b, *[r[k] for k in ("alerts", "moves", "good", "unnecessary", "harm", "pending")]]
            for (a, b), r in sorted(delivered.items())
        ],
    )
    print("\n## Overlapping subsets")
    table("Rule Lang Group Readings Alerts Exact Useful Harm", types)
    print(
        "\nCases with unanimous exact presence or absence",
        sum(len(set(v)) == 1 for v in stable.values()),
        "of",
        len(stable),
    )


if __name__ == "__main__":
    render(HERE / "raw")
