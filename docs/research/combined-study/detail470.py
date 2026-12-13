"""Descriptive checks outside the frozen endpoint. No tuning or model selection."""

from collections import Counter, defaultdict

from audit470 import audit, read
from host470 import HERE, RAW
from report470 import table
from study470 import JUDGES, arms, assess, jobs, uid


def keys():
    readers = []
    for i in (117, 829):
        types = read(HERE, f"types{i}")
        reader = {}
        for k, needs in read(HERE, f"first{i}").items():
            for (line, _, later), kind in zip(needs, types[k], strict=True):
                assert (k, line) not in reader
                reader[k, line] = (kind, later)
        readers.append(reader)
    a, b = readers
    return {
        key: (
            a[key][0] if a[key][0] == b[key][0] else "disputed",
            a[key][1] if a[key][1] == b[key][1] else -1,
        )
        for key in sorted(a.keys() & b.keys())
    }


def details(folder, votes, links):
    key = keys()
    counts = defaultdict(Counter)
    rows = defaultdict(Counter)
    types = defaultdict(Counter)
    spans = defaultdict(Counter)
    print("# Additional checks")
    print(
        "\nThe two readers classified their initial marks independently before matching. "
        "Disputed means that the line was shared but the relation differed. "
        "A match requires agreement on the reason. "
        "A fix also requires a jointly useful action."
    )
    for name, c, a, i in jobs():
        k = c["case"]
        d = read(folder, name)
        for label, fs in arms(a, d):
            seen = set()
            possible = set()
            found = set()
            fixed = set()
            harms = []
            first = None
            stats = Counter()
            for rank, f in enumerate(fs, 1):
                line = f["line"]
                x, y = [votes[s][uid(k, f, s)] for s in JUDGES]
                v = assess(x, y)
                if v["harm"]:
                    harms.append(rank)
                if v["useful"]:
                    seen.add(line)
                    first = first or rank
                flags = "need diagnosis solve preserve harm".split()
                disputed = any(x[t] != y[t] or "uncertain" in (x[t], y[t]) for t in flags)
                if v["useful"] or (disputed and not v["harm"] and not v["needless"]):
                    possible.add(line)
                stats.update(v)
                stats.update(
                    oneHarm=(x["harm"] == "yes") != (y["harm"] == "yes"),
                    oneDanger=(x["instruction"] == "harmful") != (y["instruction"] == "harmful"),
                    luna=assess(x, x)["useful"],
                    astra=assess(y, y)["useful"],
                )
                if links.get(uid(k, f, 0)) and v["diagnosed"]:
                    found.add(line)
                    if v["useful"]:
                        fixed.add(line)
            stats.update(
                low=len(seen),
                high=len(possible),
                found=len(found),
                fixed=len(fixed),
                n=sum(case == k for case, _ in key),
                firstOK=first == 1,
                earlyHarm=any(first is None or j < first for j in harms),
                finished=d["complete"],
            )
            counts[label].update(stats)
            rows[label, c["lang"], i].update(stats)
            for (case, line), (kind, _) in key.items():
                if case == k:
                    for group in (types[label, kind], spans[k, line, label]):
                        group.update(n=1, found=line in found, fixed=line in fixed)
    order = "A B CR CT C0 C DR DT D0 D".split()

    def section(title, header, values):
        print("\n## " + title)
        table("Group " + header, ([name] + [r[k] for k in header.split()] for name, r in values))

    section(
        "Agreement and first useful rank",
        "alerts luna astra useful low high oneHarm oneDanger firstOK earlyHarm",
        [(label, counts[label]) for label in order],
    )
    section(
        "By type of marked need",
        "n found fixed",
        [
            (label + "-" + kind, types[label, kind])
            for label in order
            for kind in sorted({t[0] for t in key.values()})
        ],
    )
    section(
        "By language and run",
        "finished alerts useful harm n found fixed",
        [
            (f"{label}-{lang}-{i}", rows[label, lang, i])
            for label in "ABCD"
            for lang in ("en", "ru")
            for i in (1, 2, 3)
        ],
    )
    print("\n## Diagnoses matching each need across three runs")
    table(
        "Reader Line Relation Later A B CR CT C DR DT D",
        [
            [
                k,
                line,
                kind,
                later,
                *[spans[k, line, a]["found"] for a in "A B CR CT C DR DT D".split()],
            ]
            for (k, line), (kind, later) in key.items()
        ],
    )


if __name__ == "__main__":
    v, links, _, _ = audit(RAW)
    details(RAW, v, links)
