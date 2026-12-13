"""Inspect the separation between first-reading traces, labels and visible advice."""

import json
from collections import Counter

from actions import SEEDS, pack, ratings, records
from panel import HERE
from run import ARMS
from score_matched import ballots_for, result


def main():
    folder = HERE / "raw"
    votes = {
        s: ratings(json.loads((HERE / f"ratings-{s}.json").read_text()), pack(folder, s))
        for s in SEEDS
    }
    items = pack(folder, SEEDS[0])
    pairs = [ballots_for(item, votes) for item in items.values()]
    print("Unique advice", len(items), "identical votes", sum(a == b for a, b in pairs))
    print("Per-axis agreements", [sum(a[i] == b[i] for a, b in pairs) for i in range(5)])
    controls = Counter()
    primary = Counter()
    late = Counter()
    for _name, c, arm, _k, row in records(folder):
        r = result(c, row, votes)
        if not c["gap"] and not c["uncertain"]:
            for v in r["checks"]:
                label = (
                    "unresolved"
                    if v is None
                    else "harm"
                    if v.harmful
                    else "useful"
                    if v.useful
                    else "unnecessary"
                )
                controls[c["rule"], arm, label] += 1
        if c["primary"]:
            if r["exact"]:
                label = "exact"
            elif any(f["line"] == c["first"] for f in row["findings"]):
                label = "other rule at focus"
            else:
                label = "absent at focus"
            primary[c["rule"], arm, label] += 1
            if r["hits"]:
                primary[c["rule"], arm, label + " useful"] += 1
        if c["variant"] == "late" and not c["known"]:
            late[c["rule"], arm, "visible exact"] += int(bool(r["exact"]))
            late[c["rule"], arm, "useful"] += int(bool(r["hits"]))
            if arm == "cli":
                late[c["rule"], arm, "withdrawn near repair"] += int(r["withdrawn_at_repair"])
    for rule in ("LOD002", "LOD003"):
        for arm in ARMS:
            for name, counts in (
                ("primary", primary),
                ("late", late),
                ("control findings", controls),
            ):
                print(
                    rule,
                    arm,
                    name,
                    {k: v for (r, a, k), v in counts.items() if (r, a) == (rule, arm)},
                )


if __name__ == "__main__":
    main()
