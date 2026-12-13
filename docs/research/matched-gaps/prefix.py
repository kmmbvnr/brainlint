"""Offline first-reading audit. No inference, no outcomes from author advice."""

import json
from collections import Counter, defaultdict

from panel import HERE, ballots, encode, readings
from run import verify

SEEDS = (724, 915)


def first_readings():
    verify("first.sha256")
    verify("run.sha256")
    cases = list(readings())
    votes = defaultdict(list)
    for seed in SEEDS:
        for i, pack in enumerate(ballots(cases, seed), 1):
            rows = json.loads((HERE / f"prefix-{seed}-{i}.json").read_text())
            if set(rows) != set(pack):
                raise ValueError(f"Invalid coverage {seed} batch {i}")
            for id_, data in pack.items():
                line, note = rows[id_]
                if (
                    type(line) is not int
                    or not -1 <= line <= len(data["sentences"])
                    or not note.strip()
                ):
                    raise ValueError(id_)
                votes[encode(data)].append(line)
    seen = {}
    for c in cases:
        k = encode(dict(reader=c["reader"], sentences=c["evidence"]))
        target = c["first"] or 0
        a, b = votes[k]
        if k in seen:
            if seen[k] != target or c["variant"] != "late":
                raise ValueError("Inconsistent duplicate")
            continue
        seen[k] = target
        yield c, target, a, b


def count(rows):
    total = Counter()
    for _c, t, a, b in rows:
        total.update(
            n=1,
            positive=int(t > 0),
            a=int(a == t),
            b=int(b == t),
            agree=int(a == b),
            both=int(a == b == t),
            uncertain=int(-1 in (a, b)),
            missed_by_both=int(t > 0 and a == b == 0),
            extra_both=int(t == 0 and a > 0 and b > 0),
        )
    return dict(total)


def summarize():
    rows = list(first_readings())
    groups = {
        "all": rows,
        "initial": [r for r in rows if r[0]["variant"] == "missing" and not r[0]["known"]],
    }
    for field in ("variant", "rule", "lang", "known", "role"):
        for v in sorted({c[field] for c, *_ in rows}):
            groups[f"{field}-{v}"] = [r for r in rows if r[0][field] == v]
    return {name: count(group) for name, group in groups.items()}


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
