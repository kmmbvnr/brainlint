"""Show the target and the earlier mention separately."""

import json
from collections import Counter, defaultdict

from score455 import ARMS, HERE, SEEDS, entries, proposal, token


def table(columns, rows):
    print("\n| " + " | ".join(columns.split("/")) + " |")
    print("|" + "---|" * (columns.count("/") + 1))
    for r in rows:
        assert len(r) == columns.count("/") + 1
        print("| " + " | ".join(map(str, r)) + " |")


def render():
    data = json.loads((HERE / "raw/metrics.json").read_text())
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    print("# LOD003 at line eight")
    print("""
Each full row combines eight topics and three passes. Stable requires
3/3 presence or absence. Pre is the candidate before the final gate.
Good credits a confirmed useful target edit once. Upper also allows
disputed target edits. All counts include every label and position
for harm, pending and minority harm. Rank is mean first success rank.
The state columns count natural exposure to any state, the exact
taught name and a stumble on that name respectively. Seconds sum
worker durations. Diagnostic arms only evaluate the last step.""")
    modes = ("early", "missing", "weak", "known")
    for mode in modes:
        print("\n##", mode)
        rows = []
        for arm in ARMS:
            v = Counter(data[f"{arm}|{mode}|all"])
            rows.append(
                [
                    arm,
                    v["incremental"] if not arm.startswith("gpt") else "—",
                    v["target"],
                    v["alert"],
                    v["useful"],
                    v["possible"],
                    v["label_count"],
                    v["emitted"],
                    v["harm"],
                    v["minority"],
                    v["pending"],
                    round(v["rank"] / v["useful"], 2) if v["useful"] else "—",
                    v["prior_harm"],
                    v["stable"],
                    v["failed"],
                    *[v[k] if arm == "cli" else "—" for k in ("state", "term", "stumble")],
                    round(v["usd"], 5),
                    round(v["seconds"], 2),
                ]
            )
        table(
            "Arm/Pre/Target/Any LOD003/Good/Upper/LOD003 edits/All edits/Harm/Minority/Pending/"
            "Rank/Earlier harm/Stable/Failed/State/Taught/Stumbled/USD/Seconds",
            rows,
        )
    print("\n## Retained minus window, percentage points")
    print("""
Negative target differences mean fewer alerts. Useful and possible
apply adverse and favorable dispute assignments. Intervals are
language-stratified 95% topic bootstraps.""")
    rows = []
    for key, v in data.items():
        if key.startswith("paired|"):
            rows.append(
                [
                    *key.split("|")[1:],
                    *[round(100 * v[k], 1) for k in ("mean", "lo", "hi")],
                    v["wins"],
                    v["ties"],
                    v["losses"],
                    v["sign_p"],
                ]
            )
    table("History/Measure/Mean/Low/High/Higher/Equal/Lower/Sign p", rows)
    print("\n## Earlier location sensitivity on weak introductions")
    earlier = defaultdict(Counter)
    for c, a, _, row in entries():
        if c["variant"] != "weak":
            continue
        fs = [f for f in row["findings"] if f["rule"] == "LOD003" and f["line"] in (1, 8)]
        earlier[a].update(
            first=any(f["line"] == 1 for f in fs),
            either=bool(fs),
            accepted=any(
                all(votes[s][token(s, proposal(c, f))][:5] == ["yes"] * 4 + ["no"] for s in SEEDS)
                for f in fs
            ),
        )
    table(
        "Arm/Line one/Either line/Accepted at either",
        [[a, earlier[a]["first"], earlier[a]["either"], earlier[a]["accepted"]] for a in ARMS],
    )
    print("\n## Slices")
    table(
        "History/Arm/Slice/N/Hit/Good/Upper/Edits/Harm",
        [
            [mode, a, g, *[v[k] for k in ("n", "target", "useful", "possible", "emitted", "harm")]]
            for mode in modes
            for a in ARMS
            for g in ("en", "ru", "craft", "records", "run0", "run1", "run2")
            for v in [Counter(data[f"{a}|{mode}|{g}"])]
        ],
    )


if __name__ == "__main__":
    render()
