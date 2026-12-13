"""Document-clustered comparisons. No extra weight for profiles or repeated runs."""

import json
import random
from collections import Counter, defaultdict
from statistics import mean

from audit464 import check, load, masked
from host464 import HERE, RAW, jobs
from score464 import marks, measure

ARMS = ["A", "B", "C0", "C", "D0", "D"]


def table(header, rows):
    print("\n| " + " | ".join(header.split()) + " |")
    print("|" + "---|" * len(header.split()))
    for row in rows:
        assert len(header.split()) == len(row)
        print("| " + " | ".join(map(str, row)) + " |")


def paired(groups, key, x, y):
    rng = random.Random(464)
    differences = [
        [(docs[x][key] - docs[y][key]) / 6 for docs in members.values()]
        for members in groups.values()
    ]
    values = [v for vs in differences for v in vs]
    draws = sorted(
        sum(sum(rng.choices(vs, k=len(vs))) for vs in differences) / len(values)
        for _ in range(10000)
    )
    return [round(v, 3) for v in (mean(values), draws[249], draws[9749])] + [
        sum(v > 0 for v in values),
        sum(v == 0 for v in values),
        sum(v < 0 for v in values),
    ]


def render(folder, votes, links):
    candidates = masked(folder)
    assert set(candidates) == set(links)
    for t, indexes in links.items():
        assert set(indexes) <= set(candidates[t]["needs"])
    rules = defaultdict(Counter)
    confirmed = defaultdict(set)
    totals = defaultdict(Counter)
    bydoc = defaultdict(lambda: defaultdict(lambda: defaultdict(Counter)))
    cells = defaultdict(list)
    beliefs = defaultdict(Counter)
    adjustments = defaultdict(Counter)
    runs = defaultdict(Counter)
    for name, c, a, k in jobs():
        d = load(folder, name)
        lang = c["lang"]
        topic = c["topic"]
        for arm, findings in [(a, d["findings"])] + (
            [(a + "0", d["before"])] if "before" in d else []
        ):
            for f in findings:
                result = measure(c, [f], votes, links)
                rules[f["rule"], arm].update(result)
                if result["diagnosed"]:
                    confirmed[arm].add((c["case"], f["line"]))
            r = measure(c, findings, votes, links)
            r["invalid"] = len(d.get("invalid", []))
            r["usd"] = sum(x["upper_usd"] for x in d["calls"])
            r["tokens"] = sum(x["input"] + x["output"] for x in d["calls"])
            r["seconds"] = d["seconds"]
            totals[arm].update(r)
            totals[lang, arm].update(r)
            bydoc[lang][topic][arm].update(r)
            runs[arm, k].update(r)
            cells[arm, c["case"]].append({f["line"] for f in findings})
            if c["reader"]["belief"]:
                beliefs[topic][arm] += bool(r["belief"])
        if "decisions" in d:
            for action in d["decisions"]:
                key = action["action"]
                adjustments[a][key] += 1
                f = d["before"][action["index"] - 1]
                r = measure(c, [f], votes, links)
                for field in ("useful", "harm", "diagnosed"):
                    adjustments[a][key + field] += r[field]
                if key == "ask":
                    g = dict(f, edit=action["question"])
                    r = measure(c, [g], votes, links)
                    for field in ("useful", "harm"):
                        adjustments[a]["after" + field] += r[field]
    for (arm, _case), sets in cells.items():
        assert len(sets) == 3
        totals[arm].update(stable=len(set.intersection(*sets)), ever=len(set.union(*sets)))
    print(
        "# Document comparison\n\nC0 and D0 are valid proposals before checking. Includes repeats."
    )
    fields = (
        "alerts diagnosed useful benefit upper harm needless pending "
        "informed found fixed noticed invalid"
    )
    table(
        "Group Arm " + fields,
        [
            [lang, a, *[totals[a if lang == "all" else (lang, a)][f] for f in fields.split()]]
            for lang in ("all", "en", "ru")
            for a in ARMS
        ],
    )
    print("\n## Documents, both profiles and three repeats")
    fields = (
        "alerts diagnosed useful harm needless pending "
        "informed marks found fixed early middle end pauses noticed"
    )
    table(
        "Document Arm " + fields,
        [
            [name, a, *[doc[a][f] for f in fields.split()]]
            for group in bydoc.values()
            for name, doc in group.items()
            for a in ARMS
        ],
    )
    print("\n## Paired differences per reading")
    table(
        "Contrast Metric Mean Low High Higher Equal Lower",
        [
            [x + "−" + y, key, *paired(bydoc, key, x, y)]
            for x, y in (
                ("D", "A"),
                ("C", "B"),
                ("C", "C0"),
                ("D", "D0"),
                ("D", "C"),
                ("B", "A"),
                ("C", "A"),
            )
            for key in ("benefit", "upper", "diagnosed", "harm", "informed", "found")
        ],
    )
    print("\n## Repeated lines and usage")
    table(
        "Arm Stable Ever Run1-benefit Run2 Run3 Tokens USD Seconds",
        [
            [
                a,
                r["stable"],
                r["ever"],
                *[runs[a, k]["benefit"] for k in range(3)],
                r["tokens"],
                round(r["usd"], 6),
                round(r["seconds"], 1),
            ]
            for a in "ABCD"
            for r in [totals[a]]
        ],
    )
    print("\n## Resource totals per document for the two profiles and three repeats")
    table(
        "Document Arm Tokens USD Seconds",
        [
            [name, a, doc[a]["tokens"], round(doc[a]["usd"], 6), round(doc[a]["seconds"], 2)]
            for group in bydoc.values()
            for name, doc in group.items()
            for a in "ABCD"
        ],
    )
    print("\n## Checker decisions")
    fields = (
        "keep drop dropdiagnosed dropuseful dropharm "
        "ask askdiagnosed askuseful askharm afteruseful afterharm"
    )
    table("Arm " + fields, [[a, *[r[f] for f in fields.split()]] for a, r in adjustments.items()])
    print("\n## Diagnosed belief conflicts out of three")
    table(
        "Document " + " ".join(ARMS), [[name, *[r[a] for a in ARMS]] for name, r in beliefs.items()]
    )
    print("\n## Keyed opportunities including later repairs")
    for lang, group in bydoc.items():
        print("\n", lang)
        for name in group:
            items = [c for _, c, a, k in jobs() if c["topic"] == name and a == "A" and k == 0]
            pos = Counter()
            for c in items:
                for i, later, _, _ in marks(c):
                    pos[
                        "early"
                        if i <= len(c["lines"]) // 3
                        else "middle"
                        if i <= 2 * len(c["lines"]) // 3
                        else "end"
                    ] += 3
                    pos["later"] += 3 * bool(later)
            print("-", name, pos["early"], pos["middle"], pos["end"], pos["later"])

    print("\n## Exploratory diagnoses / messages by proposed rule")
    rows = []
    for rule in sorted({key[0] for key in rules}):
        counts = [rules[rule, arm] for arm in ARMS]
        rows.append([rule] + [f"{v['diagnosed']}/{v['alerts']}" for v in counts])
    table("Rule " + " ".join(ARMS), rows)
    skill = confirmed["B"] | confirmed["C0"] | confirmed["D0"]
    cli = confirmed["A"]
    print("\nDistinct confirmed reader-lines across runs")
    print("A", len(cli), "B/C0/D0", len(skill), "intersection", len(cli & skill))


if __name__ == "__main__":
    votes, _, _ = check(RAW, False)
    render(RAW, votes, json.loads((HERE / "links.json").read_text()))
