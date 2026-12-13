"""Apply the same joint judgments to each appearance of a masked suggestion."""

import json
from collections import Counter

from docs464 import HERE, SEEDS, cases, digest, encode, ident
from judge464 import SEEDS as JUDGES


def marks(c):
    a, b = [json.loads((HERE / f"first-{s}.json").read_text())[ident(s, c)] for s in SEEDS]
    for i, v, resolution in a:
        assert (
            1 <= i <= len(c["lines"])
            and v
            and (resolution == 0 or i < resolution <= len(c["lines"]))
        )
        matches = [w for j, w, m in b if (i, resolution) == (j, m)]
        if matches:
            assert len(matches) == 1
            yield [i, resolution, v, matches[0]]


def item_id(seed, c, f):
    item = {key: f[key] for key in ("line", "reason", "edit")}
    return digest(str(seed) + encode([c["case"], item]))[:14]


def assess(a, b):
    harm = a["harm"] == b["harm"] == "yes"
    diagnosis = all(v[k] == "yes" for v in [a, b] for k in ("need", "diagnosis"))
    useful = diagnosis and all(
        v[k] == "yes" and v["harm"] == "no" for v in [a, b] for k in ("solve", "preserve")
    )
    needless = a["need"] == b["need"] == "no" and a["harm"] == b["harm"] == "no"
    pending = not (harm or needless or useful) and any(
        a[k] != b[k] or "uncertain" in (a[k], b[k])
        for k in ("need", "diagnosis", "solve", "preserve", "harm")
    )
    belief = diagnosis and a["belief"] == b["belief"] == "yes"
    return Counter(
        diagnosed=diagnosis,
        useful=useful,
        harm=harm,
        needless=needless,
        pending=pending,
        belief=belief,
    )


def measure(c, findings, votes, links):
    r = Counter(
        n=1, alerts=len(findings), informed=len(findings) if c["case"].endswith("-expert") else 0
    )
    keys = list(marks(c))
    diagnosed = set()
    useful = set()
    positions = set()
    possible = set()
    for f in findings:
        ids = [item_id(s, c, f) for s in JUDGES]
        v = assess(*(votes[t] for t in ids))
        r.update(v)
        if v["useful"]:
            positions.add(f["line"])
        if v["useful"] or v["pending"]:
            possible.add(f["line"])
        for j, (line, _, _, _) in enumerate(keys):
            if line == f["line"] and j in links[ids[0]]:
                if v["diagnosed"]:
                    diagnosed.add(j)
                if v["useful"]:
                    useful.add(j)
    r.update(
        benefit=len(positions),
        upper=len(possible),
        found=len(diagnosed),
        fixed=len(useful),
        marks=len(keys),
    )
    for j, (line, later, _, _) in enumerate(keys):
        where = (
            "early"
            if line <= len(c["lines"]) // 3
            else "middle"
            if line <= 2 * len(c["lines"]) // 3
            else "end"
        )
        r[where] += j not in diagnosed
        if later:
            r["pauses"] += 1
            r["noticed"] += j in diagnosed
    return r


if __name__ == "__main__":
    print(encode({c["case"]: list(marks(c)) for c in cases()}))
