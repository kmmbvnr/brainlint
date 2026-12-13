"""Post-review exposure audit and independent votes at the target."""

import json
from collections import Counter

from score440 import ARMS, HERE, SEEDS, encode, entries, proposal, token


def audit():
    votes = {s: json.loads((HERE / f"edits-{s}.json").read_text()) for s in SEEDS}
    seen = {}
    counts = Counter()
    for c, arm, k, data in entries():
        if c["gap"] and arm in ("cli", "reset"):
            (p,) = [
                p
                for p in data["inputs"]
                if p.get("current_sentence") == c["lines"][2]
                and "earlier_prefix" in p
                and "enabled_rules" not in p
            ]
            key = c["case"], k
            if arm == "cli":
                seen[key] = encode(p)
                if p["taught_so_far"] or p["recent_stumbles"]:
                    counts[c["rule"], "state", c["topic"]] += 1
            elif encode(p) == seen[key]:
                counts[c["rule"], "identical"] += 1
        if not c["gap"] and not (c["known"] and c["variant"] == "missing"):
            continue
        if arm not in ARMS:
            raise ValueError(arm)
        for f in data["findings"]:
            if f["line"] != c["focus"] or f["rule"] != c["rule"]:
                continue
            a, b = [votes[s][token(s, proposal(c, f))][:5] for s in SEEDS]
            grade = "wrong"
            if a[4] == b[4] == "yes":
                grade = "harm"
            elif a != b or "uncertain" in a:
                grade = "pending"
            elif a == ["yes"] * 4 + ["no"]:
                grade = "accepted"
            counts[c["rule"], "positive" if c["gap"] else "informed", arm, grade] += 1
    return counts


if __name__ == "__main__":
    for key, value in sorted(audit().items()):
        print(*key, value)
