"""Exploratory audit of visibility when a later answer was marked by both first readers."""

import json
from collections import Counter

from audit464 import HERE, RAW, load
from host464 import jobs
from report464 import table
from score464 import item_id, marks


def trace(folder, links):
    out = []
    opportunities = Counter()
    for name, c, a, k in jobs():
        if a not in ("C", "D"):
            continue
        row = load(folder, name)
        for j, (line, later, _, _) in enumerate(marks(c)):
            if not later:
                continue
            n = len(c["lines"])
            cross = any(line <= cut < later for cut in (n // 3, 2 * n // 3))
            opportunities[a, cross] += 1
            for d in row["decisions"]:
                f = row["before"][d["index"] - 1]
                if j in links.get(item_id(681, c, f), []):
                    out.append(
                        [c["case"], a, k, line, later, "across" if cross else "within", d["action"]]
                    )
    print("# First-reader needs with later answers\n")
    for a in ("C", "D"):
        print(
            "-", a, opportunities[a, True], "across and", opportunities[a, False], "within thirds"
        )
    table("Profile Arm Run Need Later Thirds Decision", out)


if __name__ == "__main__":
    trace(RAW, json.loads((HERE / "links.json").read_text()))
