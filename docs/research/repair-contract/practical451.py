"""Exploratory comparisons requested during review. Same outcome and bootstrap."""

import json
from collections import Counter, defaultdict
from statistics import mean

from report451 import table
from score451 import HERE, SEEDS, cases, entries, grade, item, paired, token


def practical(folder):
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    values = defaultdict(Counter)
    for c, a, k, source, row in entries(folder):
        if not c["gap"] or source:
            continue
        r = values[c["case"], a, k]
        for f in row["findings"]:
            if f["line"] != 3 or f["rule"] != c["rule"] or f["edit"] == "KEEP":
                continue
            g = grade(*(votes[s][token(s, item(c, f, source))] for s in SEEDS))
            r["good"] |= g["good"]
            r["upper"] |= g["good"] or g["pending"]
    rows = []
    for rule in ("LOD002", "LOD003"):
        for arm in ("cli", "gpt-6-astra", "gpt-6-luna"):
            for left, right in (("good", "upper"), ("upper", "good")):
                diffs = defaultdict(list)
                for c in cases():
                    if c["gap"] and c["rule"] == rule:
                        diffs[c["lang"]].append(
                            mean(
                                values[c["case"], "ask", k][left] - values[c["case"], arm, k][right]
                                for k in range(3)
                            )
                        )
                v = paired(diffs)
                rows.append(
                    [
                        rule,
                        arm,
                        left,
                        *[round(v[x] * 100, 1) for x in ("mean", "lo", "hi")],
                        v["wins"],
                        v["ties"],
                        v["losses"],
                        v["sign_p"],
                    ]
                )
    return rows


if __name__ == "__main__":
    print("# Exploratory ask minus reference, percentage points without author notes\n")
    table("Rule/Reference/Scenario/Mean/Low/High/Wins/Ties/Losses/Sign p", practical(HERE / "raw"))
