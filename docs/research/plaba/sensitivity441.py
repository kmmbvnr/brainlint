"""Post-review descriptive checks. No prediction selection."""

import json
import random
from collections import Counter, defaultdict
from statistics import mean

from analyze441 import ARMS, HERE, inventory, observations, run


def slopes(data, flags, index):
    # Precompute each cluster's contributions to X'X and X'y.
    groups = {}
    for p, w, x, ids, y in data:
        features = [*x, flags[ids[0]]]
        n = len(features)
        sums = groups.setdefault((p, w)[index], [0.0] * (n * (n + 1)))
        for i, v in enumerate(features):
            for j, u in enumerate([*features, y]):
                sums[i * (n + 1) + j] += u * v

    def slope(keys):
        total = [0.0] * (n * (n + 1))
        for k in keys:
            total = [a + b for a, b in zip(total, groups[k], strict=True)]
        m = [total[i : i + n + 1] for i in range(0, len(total), n + 1)]
        if not m[-1][-2]:
            return None
        for i in range(1, n):
            m[i][i] += 1e-6
        for i in range(n - 1):
            for j in range(i + 1, n):
                ratio = m[j][i] / m[i][i]
                for z in range(i, n + 1):
                    m[j][z] -= ratio * m[i][z]
        return m[-1][-1] / m[-1][-2]

    keys = sorted(groups)
    rng = random.Random(441)
    draws = sorted(
        x for _ in range(2000) if (x := slope(rng.choices(keys, k=len(keys)))) is not None
    )
    nboot = len(draws)
    return [
        round(v, 3) for v in (slope(keys), draws[int(0.025 * nboot)], draws[int(0.975 * nboot) - 1])
    ] + [nboot]


def peer(data):
    ratings = defaultdict(dict)
    for _, w, _, ids, y in data:
        ratings[ids[0]][w] = y
    assert all(len(values) == 3 for values in ratings.values())
    other = {}
    linked = []
    for p, w, x, ids, y in data:
        uid = ids[0]
        other[uid, w] = mean(value for who, value in ratings[uid].items() if who != w)
        linked.append((p, w, x, [(uid, w)], y))
    return run(linked, other)


def report():
    data = observations()["perceived_understanding"]
    docs = inventory()
    records = [json.loads(s) for s in (HERE / "flags.jsonl").read_text().splitlines()]
    print("Other two readers", *[round(x, 5) for x in peer(data)])
    for arm in ARMS:
        for labels in [("LOD002", "LOD003"), ("LOD002",), ("LOD003",)]:
            flags = Counter()
            for r in records:
                if r["arm"] == arm:
                    for i in {i for i, label in r["flags"] if label in labels}:
                        flags[docs[r["doc"]][i - 1]["sentence_uid"]] += 1 / 3
            print(arm, "+".join(labels), len(flags), "pair", *slopes(data, flags, 0))
            if len(labels) == 2:
                print("worker", *slopes(data, flags, 1))
                for bucket in (0, 1, 2):
                    ys = [
                        y
                        for _, _, _, ids, y in data
                        if (0 if not flags[ids[0]] else 2 if flags[ids[0]] == 1 else 1) == bucket
                    ]
                    print("ratings", len(ys), round(mean(ys), 3))


if __name__ == "__main__":
    report()
