import json
from collections import Counter

from score458 import HERE, routes


def table(head, rows):
    print("\n| " + head.replace("/", " | ") + " |")
    print("|" + "---|" * (head.count("/") + 1))
    for row in rows:
        assert len(row) == head.count("/") + 1
        print("| " + " | ".join(map(str, row)) + " |")


def render(path):
    data = json.loads(path.read_text())
    print("""# Rule scope comparison

Hit means exact line and label on a positive. Good requires both judges
to endorse the edit. Upper includes unsettled exact hits. Clear and prior
count readings with the tested label anywhere. Each denominator is 24.
Other counts proposals carrying a different label. Stable includes
3/3 silence. Rank averages first confirmed successes. Harm and pending
include every label. Time is summed worker seconds.""")
    for rule in ("MIS001", "REF001"):
        print("\n##", rule)
        rows = []
        slices = []
        for a in routes():
            r, p, c, k = [
                Counter(data[f"{rule}|{a}|{s}"]) for s in ("all", "missing", "early", "known")
            ]
            good = p["useful"]
            rows.append(
                [
                    a,
                    p["target"],
                    good,
                    p["possible"],
                    c["alert"],
                    k["alert"],
                    r["emitted"],
                    r["other"],
                    round(good / r["emitted"], 3) if r["emitted"] else "—",
                    r["harm"],
                    r["minority"],
                    r["pending"],
                    round(p["rank"] / good, 1) if good else "—",
                    p["prior_harm"],
                    r["stable"],
                    r["failed"],
                    round(r["usd"], 5),
                    round(r["seconds"], 1),
                ]
            )
            for s in ("en", "ru", "settled", "run0", "run1", "run2"):
                x, y, z = [
                    Counter(data.get(f"{rule}|{a}|{s}-{mode}", {}))
                    for mode in ("missing", "early", "known")
                ]
                slices.append(
                    [
                        a,
                        s,
                        x["n"],
                        x["target"],
                        x["useful"],
                        x["possible"],
                        y["n"] + z["n"],
                        y["alert"] + z["alert"],
                        x["harm"] + y["harm"] + z["harm"],
                    ]
                )
        table(
            "Arm/Hit/Good/Upper/Clear/Prior/All/Other/Precision/Harm/Minority/Pending/"
            "Rank/Earlier harm/Stable of 24/Failed/USD/Seconds",
            rows,
        )
        print("\n### Split minus joint, percentage points")
        rows = []
        for model in ("luna", "astra"):
            for measure in ("target", "useful", "possible"):
                v = data[f"{rule}|{model}|{measure}"]
                rows.append(
                    [
                        model,
                        measure,
                        *[round(v[k] * 100, 1) for k in ("mean", "lo", "hi")],
                        v["wins"],
                        v["ties"],
                        v["losses"],
                        v["sign_p"],
                    ]
                )
        table("Model/Scenario/Mean/Low/High/Wins/Ties/Losses/Sign p", rows)
        print("\n### Overlapping subsets")
        table("Arm/Subset/N/Hit/Good/Upper/Controls/Alerts/Harm", slices)


if __name__ == "__main__":
    render(HERE / "raw/metrics.json")
