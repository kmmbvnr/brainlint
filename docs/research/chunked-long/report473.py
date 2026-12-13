"""Report generator for #473: document-weighted recall, precision, harm, and resources."""

from collections import Counter, defaultdict
from statistics import mean

from replay473 import audit
from study473 import (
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
    readings,
    span,
    vid,
)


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
    arms = ["A", "B", "C"]
    overall = defaultdict(Counter)
    docs = defaultdict(Counter)
    splits = defaultdict(Counter)
    categories = defaultdict(Counter)
    location = defaultdict(Counter)
    anchors = []
    incomplete = []
    marked = defaultdict(Counter)
    checks = defaultdict(Counter)
    for k, a, i, ok, all_fs in readings(folder):
        item = load(folder / f"{k}-{a}-{i}.json")
        cost = item["usd"]
        elapsed = item["seconds"]
        m = item["model"][next(iter(item["model"]))]
        tokens = sum(
            m.get(key, 0)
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
        for f in fs:
            if span(DOCS[k], f) is None:
                v = joint(votes, k, f)
                anchors.append([k, a, i, f["line"], v["dx"], v["useful"], v["harm"]])
        clean = [load(HERE / f"first{r}.json")[k]["clean"] for r in READERS]
        stats, hits = evaluate(k, fs, votes, links)
        stats.update(
            complete=int(ok),
            empty=int(ok and not fs),
            usd=cost,
            seconds=elapsed,
            tokens=tokens,
            turns=item["turns"],
        )
        for f in fs:
            v = joint(votes, k, f)
            vs = [votes[s][vid(s, k, f)] for s in SEEDS]
            cats = [r["category"] for r in vs]
            cat = cats[0] if cats[0] == cats[1] else "disputed"
            categories[a, cat].update(v)
            coverage = [bool(r) and r[0] <= f["line"] <= r[1] for r in clean]
            stats.update(
                clean1=int(coverage[0]),
                clean2=int(coverage[1]),
                shared=int(all(coverage)),
                sharedNeedless=int(all(coverage)) * v["needless"],
            )
            for r, judge in zip(vs, ["luna", "astra"], strict=True):
                stats[judge] += int(
                    all(r[x] == "yes" for x in ("need", "correct", "useful"))
                    and r["harm"] == "no"
                )
        for n, (x, y) in marks(k).items():
            relation = x[1] if x[1] == y[1] else "disputed"
            third = ["early", "middle", "late"][(n - 1) * 3 // len(DOCS[k].splitlines())]
            for key in (relation, third):
                splits[a, key].update(n=1, hit=int(n in hits), miss=int(n not in hits))
            marked[k, n][a] += int(n in hits)
        docs[k, a].update(stats)
        overall[a].update(stats)
        location[k[:2], a].update(stats)
        checks[k, a, i] = stats

    print("# Chunked long-document results")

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
            for x, y in [("C", "A"), ("C", "B"), ("B", "A")]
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
        "Doc Line Kind A B C",
        [[k, n, marks(k)[n][0][1], *[r[a] for a in arms]] for (k, n), r in sorted(marked.items())],
    )
    summary("Model resources", "usd seconds tokens turns", [(a, overall[a]) for a in arms])
    table("Invalid anchors", "Doc Arm Run Line Correct Useful Harm", sorted(anchors))
    table("Incomplete outputs", "Doc Arm Run Intact", sorted(incomplete))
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
