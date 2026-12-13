"""Review sensitivity. Read diagnostic screens, including those without a judge call."""

import json
from collections import defaultdict

from run455 import HERE, jobs

# isort: split
from score455 import paired


def audit_gates(folder):
    seen = {}
    hits = defaultdict(int)
    for name, c, arm, _k in jobs():
        if arm not in ("window", "retained"):
            continue
        row = json.loads((folder / f"{name}.json").read_text())
        calls = row["recording"]["goal_responses"].values()
        (p,) = [
            {q["name"]: q["probability"] for q in call["answers"]}
            for call in calls
            if any(q["name"] == "stumble" for q in call["answers"])
        ]
        key = c["topic"], c["variant"], arm
        assert seen.setdefault(key, p) == p
        passed = any(v >= (0.50 if rule == "LOD002" else 0.70) for rule, v in p.items())
        assert passed == any("enabled_rules" in x for x in row["inputs"])
        hits[key] += any(f["rule"] == "LOD003" and f["line"] == 8 for f in row["findings"])
    return seen, hits


def render(folder):
    seen, hits = audit_gates(folder)
    print("# Diagnostic screen audit\n")
    print("| Topic | History | Arm | LOD003 | LOD002 | REF001 | Trigger | Delivered of 3 |")
    print("|---|---|---|---|---|---|---|---|")
    diffs = defaultdict(list)
    for key, p in sorted(seen.items()):
        triggers = [k for k, v in p.items() if v >= (0.5 if k == "LOD002" else 0.7)]
        print(
            "| "
            + " | ".join(
                map(
                    str,
                    [
                        *key,
                        p["LOD003"],
                        p["LOD002"],
                        p["REF001"],
                        ", ".join(triggers) or "—",
                        hits[key],
                    ],
                )
            )
            + " |"
        )
        topic, mode, arm = key
        if mode == "early" and arm == "retained":
            t = [hits[topic, m, a] for a in ("retained", "window") for m in ("early", "missing")]
            diffs["en" if int(topic) < 4 else "ru"].append((t[0] - t[1] - t[2] + t[3]) / 3)
    print("\nExploratory difference in changes, taught minus unrelated\n")
    print(paired(diffs))


if __name__ == "__main__":
    render(HERE / "raw")
