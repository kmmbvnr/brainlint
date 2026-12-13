"""Tabulate assigned readings, including incomplete reviews in denominators."""

import random
from collections import Counter, defaultdict
from statistics import mean

from audit470 import audit, costs, read
from host470 import RAW
from study470 import arms, jobs, score


def paired(doc, x, y, key):
    rng = random.Random(470)
    diffs = [[(v[x][key] - v[y][key]) / 6 for v in topics.values()] for topics in doc.values()]
    all_d = [d for ds in diffs for d in ds]
    draws = sorted(
        mean([z for ds in diffs for z in rng.choices(ds, k=len(ds))]) for _ in range(10000)
    )
    return [round(x, 3) for x in [mean(all_d), draws[249], draws[9749]]] + [
        sum(x > 0 for x in all_d),
        sum(x == 0 for x in all_d),
        sum(x < 0 for x in all_d),
    ]


def table(header, rows):
    fields = header.split()
    print("\n| " + " | ".join(fields) + " |")
    print("|" + "---|" * len(fields))
    for row in rows:
        assert len(row) == len(fields)
        print("| " + " | ".join(map(str, row)) + " |")


def render(folder, votes, links):
    totals = defaultdict(Counter)
    doc = defaultdict(lambda: defaultdict(lambda: defaultdict(Counter)))
    rules = defaultdict(Counter)
    language_rules = defaultdict(Counter)
    cells = defaultdict(list)
    failures = []
    checker = defaultdict(Counter)
    for name, c, a, _i in jobs():
        d = read(folder, name)
        k = c["case"]
        usd, tokens = costs(a, d)
        totals[a].update(usd=usd, tokens=tokens, seconds=d["seconds"], complete=d["complete"])
        if a in "CD":
            totals[a].update(
                denied=sum(t["denied"] for t in d["calls"]),
                retries=sum(out.startswith("Correct and retry") for _, out in d["trace"]),
            )
            if d["steps"] and d["steps"][-1]["phase"] == "check":
                for r, f in zip(d["steps"][-1]["reply"], d["before"], strict=True):
                    key = "kept" if r["diagnosis"] == "keep" or r["later"] else "removed"
                    checker[a, key].update(score(k, [f], votes, links)[0])
                    checker[a, key].update(
                        later=bool(r["later"]), ask=r["edit"] == "ask", veto=r["edit"] == "drop"
                    )
        if not d["complete"]:
            failures.append((name, d["calls"][-1]["phase"]))
        for arm, fs in arms(a, d):
            row, byrule = score(k, fs, votes, links)
            cells[arm, k].append({f["line"] for f in fs})
            totals[arm].update(row)
            totals[arm, c["lang"]].update(row)
            doc[c["lang"]][c["topic"]][arm].update(row)
            for rule, v in byrule.items():
                rules[arm, rule].update(v)
                language_rules[arm, c["lang"], rule].update(v)
    for (arm, _), sets in cells.items():
        assert len(sets) == 3
        totals[arm].update(stable=len(set.intersection(*sets)), ever=len(set.union(*sets)))
    order = "A B CR CT C0 C DR DT D0 D".split()
    print("# Frozen results\n\nR and T are reading and terms. 0 combines both before checking.")

    def section(title, cols, rows):
        print("\n## " + title)
        table(
            "Group " + cols, [[label] + [round(v[k], 4) for k in cols.split()] for label, v in rows]
        )

    base = "alerts diagnosed instruction unneeded danger useful needless harm"
    section(
        "All assigned readings",
        base + " benefit informed found marks stable ever",
        [(a, totals[a]) for a in order],
    )
    section(
        "By proposed rule",
        base,
        [(a + "-" + r, rules[a, r]) for a in order for r in sorted({x[1] for x in rules})],
    )
    section(
        "By language and proposed rule where emitted",
        base,
        [("-".join(k), v) for k, v in sorted(language_rules.items())],
    )
    section(
        "By language",
        base + " benefit informed found marks",
        [(a + "-" + lang, totals[a, lang]) for lang in ("en", "ru") for a in order],
    )
    section(
        "Host and resources",
        "complete retries denied usd tokens seconds",
        [(a, totals[a]) for a in "ABCD"],
    )
    section(
        "Original proposals by checker decision",
        base + " later ask veto",
        [(a + "-" + p, v) for (a, p), v in sorted(checker.items())],
    )
    print("\n## Paired differences")
    table(
        "Pair Measure Delta Lower Upper Wins Ties Losses",
        [
            [x + "-" + y, key, *paired(doc, x, y, key)]
            for x, y in ("CB", "CA", "DC", ("C", "C0"), ("D", "D0"))
            for key in ["benefit", "diagnosed", "instruction", "found"]
        ],
    )
    section(
        "By document",
        "alerts diagnosed instruction useful benefit harm found marks",
        [
            (name + "-" + a, v[a])
            for topics in doc.values()
            for name, v in topics.items()
            for a in "ABCD"
        ],
    )
    print("\n## Incomplete attempts")
    table("Run Pass", sorted(failures))


if __name__ == "__main__":
    votes, links, _, _ = audit(RAW)
    render(RAW, votes, links)
