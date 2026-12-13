"""Document-weighted results, location filtering and prespecified controls."""

from collections import Counter, defaultdict
from statistics import mean

from long422 import (
    DOCS,
    HERE,
    PROFILES,
    RAW,
    READERS,
    SEEDS,
    delta,
    evaluate,
    joint,
    load,
    marks,
    span,
    vid,
)
from recovery422 import readings
from replaylong import audit


def pct(x, y):
    return round(100 * x / y, 2) if y else "—"


def table(title, cols, rows):
    print("\n## " + title + "\n")
    print("| " + " | ".join(cols.split()) + " |")
    print("|" + "---|" * len(cols.split()))
    for r in rows:
        assert len(r) == len(cols.split())
        print("| " + " | ".join(str(v) for v in r) + " |")


def display(folder, votes, links):
    arms = ["A", "B", "C", "A-filter"]
    overall = defaultdict(Counter)
    docs = defaultdict(Counter)
    splits = defaultdict(Counter)
    categories = defaultdict(Counter)
    location = defaultdict(Counter)
    anchors = []
    incomplete = []
    marked = defaultdict(Counter)
    sensitivity = defaultdict(Counter)
    checks = defaultdict(Counter)
    for k, a, i, ok, all_fs in readings(folder):
        item = load(folder / f"{k}-{a}-{i}.json")
        cost = item["usd"]
        time = item["seconds"]
        m = item["model"][next(iter(item["model"]))]
        tokens = sum(
            m[key]
            for key in [
                "inputTokens",
                "outputTokens",
                "cacheReadInputTokens",
                "cacheCreationInputTokens",
            ]
        )
        fs = all_fs if ok else []
        if not ok:
            incomplete.append([k, a, i, len(all_fs)])
        filtered = []
        for f in fs:
            offsets = span(DOCS[k], f)
            if offsets:
                assert DOCS[k][slice(*offsets)] == f["quote"]
                filtered.append(f)
            else:
                v = joint(votes, k, f)
                anchors.append([k, a, i, f["line"], v["dx"], v["useful"], v["harm"]])
        clean = [load(HERE / f"first{r}.json")[k]["clean"] for r in READERS]
        for label, group in ((a, fs), ("C" if a == "B" else "A-filter", filtered)):
            stats, hits = evaluate(k, group, votes, links)
            stats.update(complete=ok, empty=ok and not group, usd=cost, seconds=time, tokens=tokens)
            for f in group:
                v = joint(votes, k, f)
                vs = [votes[s][vid(s, k, f)] for s in SEEDS]
                cats = [r["category"] for r in vs]
                cat = cats[0] if cats[0] == cats[1] else "disputed"
                categories[label, cat].update(v)
                coverage = [bool(r) and r[0] <= f["line"] <= r[1] for r in clean]
                stats.update(
                    clean1=coverage[0],
                    clean2=coverage[1],
                    shared=all(coverage),
                    sharedNeedless=all(coverage) * v["needless"],
                )
                for r, judge in zip(vs, ["luna", "astra"], strict=True):
                    stats[judge] += (
                        all(r[x] == "yes" for x in ("need", "correct", "useful"))
                        and r["harm"] == "no"
                    )
            for n, (x, y) in marks(k).items():
                relation = x[1] if x[1] == y[1] else "disputed"
                third = ["early", "middle", "late"][(n - 1) * 3 // len(DOCS[k].splitlines())]
                for key in (relation, third):
                    splits[label, key].update(n=1, hit=n in hits, miss=n not in hits)
                marked[k, n][label] += n in hits
            docs[k, label].update(stats)
            overall[label].update(stats)
            location[k[:2], label].update(stats)
            checks[k, label, i] = stats
        for label, group in [(a + "-intact", all_fs), (a + "-first", fs[:1])]:
            st, _ = evaluate(k, group, votes, links)
            sensitivity[k, label].update(st)
    print("# Whole-document results")

    def result(label, r, ks):
        return [
            label,
            r["complete"],
            r["empty"],
            r["n"],
            r["dx"],
            r["useful"],
            pct(r["useful"], r["n"]),
            r["harm"],
            r["minority"],
            r["hit"],
            r["marks"],
            r["exact"],
            round(100 * mean(docs[k, label]["hit"] / docs[k, label]["marks"] for k in ks), 2),
        ]

    header = "Arm Done Empty Alerts Correct Useful Useful% Harm OneHarm Hit Marks Exact Recall%"
    table("All readings", header, [result(a, overall[a], PROFILES) for a in arms])
    for lang in ("en", "ru"):
        table(
            lang.upper(),
            header,
            [
                result(a, location[lang, a], [k for k in PROFILES if k.startswith(lang)])
                for a in arms
            ],
        )
    table(
        "Paired recall differences in percentage points",
        "Pair Delta Lower Upper Wins Ties Losses",
        [
            [
                x + "−" + y,
                *[round(100 * z, 2) for z in delta(docs, x, y)],
                *[
                    sum(
                        (
                            (docs[k, x]["hit"] > docs[k, y]["hit"])
                            - (docs[k, x]["hit"] < docs[k, y]["hit"])
                        )
                        == sign
                        for k in PROFILES
                    )
                    for sign in [1, 0, -1]
                ],
            ]
            for x, y in [("B", "A"), ("C", "A"), ("C", "B"), ("A-filter", "A")]
        ],
    )

    def summary(title, cols, groups):
        table(
            title,
            "Group " + cols,
            ([key, *[round(r[t], 5) for t in cols.split()]] for key, r in groups),
        )

    summary(
        "Judge votes and controls",
        "luna astra useful uncertain needless clean1 clean2 shared sharedNeedless",
        [(a, overall[a]) for a in arms],
    )
    summary(
        "Needs by type and position",
        "n hit miss",
        [(a + "-" + k, r) for (a, k), r in sorted(splits.items())],
    )
    summary(
        "Messages by judged type",
        "n dx useful harm minority",
        [(a + "-" + k, r) for (a, k), r in sorted(categories.items())],
    )
    summary(
        "Per document",
        "complete n dx useful harm hit marks exact",
        [(k + "-" + a, docs[k, a]) for k in PROFILES for a in arms],
    )
    table(
        "Per marked need",
        "Doc Line Kind A B C A-filter",
        [[k, n, marks(k)[n][0][1], *[r[a] for a in arms]] for (k, n), r in sorted(marked.items())],
    )
    summary("Model resources", "usd seconds tokens", [(a, overall[a]) for a in "AB"])
    table("Invalid anchors removed", "Doc Arm Run Line Correct Useful Harm", sorted(anchors))
    table("Incomplete outputs", "Doc Arm Run Intact", sorted(incomplete))
    paired = {(k, a, i): (ok, fs) for k, a, i, ok, fs in readings(folder)}
    rows = []
    for variant in ("complete", "same-count"):
        for a in "AB":
            per_doc = defaultdict(Counter)
            total = Counter()
            for (k, arm, i), (ok, fs) in paired.items():
                other, g = paired[k, "A" if a == "B" else "B", i]
                if not (arm == a and ok and other):
                    continue
                selection = fs if variant == "complete" else fs[: min(len(fs), len(g))]
                row, _ = evaluate(k, selection, votes, links)
                per_doc[k].update(row)
                total.update(row)
            assert len(per_doc) == len(PROFILES)
            rows.append(
                [
                    variant,
                    a,
                    total["n"],
                    total["useful"],
                    total["harm"],
                    total["hit"],
                    total["marks"],
                    round(100 * mean(r["hit"] / r["marks"] for r in per_doc.values()), 2),
                ]
            )
    table(
        "Post-hoc matched complete pairs",
        "Selection Arm Alerts Useful Harm Hits Marks Recall%",
        rows,
    )
    table(
        "Descriptive sensitivity",
        "Selection Alerts Correct Useful Harm Hits Recall%",
        [
            [
                a,
                *[
                    sum(sensitivity[k, a][field] for k in PROFILES)
                    for field in ["n", "dx", "useful", "harm", "hit"]
                ],
                round(
                    100
                    * mean(sensitivity[k, a]["hit"] / sensitivity[k, a]["marks"] for k in PROFILES),
                    2,
                ),
            ]
            for a in ["A-intact", "B-intact", "A-first", "B-first"]
        ],
    )
    summary(
        "By language and repetition",
        "complete n useful harm hit marks",
        [
            (
                lang + "-" + a + "-" + str(i),
                sum((checks[k, a, i] for k in PROFILES if k.startswith(lang)), Counter()),
            )
            for lang in ["en", "ru"]
            for a in arms
            for i in [1, 2, 3]
        ],
    )


if __name__ == "__main__":
    v, links, _, _ = audit(RAW)
    display(RAW, v, links)
