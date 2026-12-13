import json
from collections import Counter, defaultdict

from score460 import HERE, ROUTES, SEEDS, admit, entries, first, measure


def table(columns, rows):
    print("\n| " + columns.replace("/", " | ") + " |")
    print("|" + "---|" * (columns.count("/") + 1))
    for r in rows:
        assert len(r) == columns.count("/") + 1
        print("| " + " | ".join(map(str, r)) + " |")


def render():
    data = json.loads((HERE / "raw/metrics.json").read_text())
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    agreed = {c["case"] for c, t, a, b in first() if a == b == t}
    raw = {(c["case"], a, k): r for c, a, k, r in entries()}
    settled = defaultdict(Counter)
    for c, a, k, d in entries():
        if c["case"] not in agreed:
            continue
        settled[c["family"], a, c["gap"]].update(measure(c, d, votes))
        if a == "gpt-6-astra":
            for route, t in [("screen70", 0.7), ("screen50", 0.5)]:
                lines = admit(raw[c["case"], "cli", k]["screens"], t)
                f = [v for v in d.get("findings", []) if v["line"] in lines]
                settled[c["family"], route, c["gap"]].update(measure(c, dict(d, findings=f), votes))
    print("""# Access to term advice

Each family has 24 positives, 24 supplied and 24 informed readings.
Lines counts all 216 lines in the family. Access counts target lines
on positives. Hit and control alerts use the exact label at line three.
Good and Upper are useful recall numerators under confirmed and inclusive
assignments. Stable counts unanimous hit presence or absence. Actions
and harms include all delivered labels. Simulated screens have no
observed runtime. Real elapsed seconds sum worker times.""")
    for family in ("standard", "local"):
        print("\n##", family)
        rows = []
        extra = []
        slices = []
        for a in ROUTES:
            v, p, e, k = [
                Counter(data[f"{family}|{a}|{s}"]) for s in ("all", "missing", "early", "known")
            ]
            rows.append(
                [
                    a,
                    v["lines"],
                    p["access"],
                    p["hit"],
                    p["good"],
                    p["upper"],
                    e["hit"],
                    k["hit"],
                    v["term"],
                    v["all"],
                    v["harm"],
                    v["minority"],
                    v["pending"],
                    v["unsupported"],
                    v["needless"],
                    v["disputed_request"],
                    v["stable"],
                    v["failed"],
                ]
            )
            pos, neg = [settled[family, a, b] for b in (True, False)]
            extra.append(
                [
                    a,
                    round(p["rank"] / p["good"], 2) if p["good"] else "—",
                    p["earlier"],
                    round(v["usd"], 5) if not a.startswith("screen") else "—",
                    round(v["seconds"], 2) if not a.startswith("screen") else "—",
                    pos["n"],
                    pos["good"],
                    pos["upper"],
                    neg["n"],
                    neg["hit"],
                ]
            )
            for s in ("en", "ru", "run0", "run1", "run2"):
                x, y, z = [
                    Counter(data[f"{family}|{a}|{s}-{mode}"])
                    for mode in ("missing", "early", "known")
                ]
                slices.append(
                    [
                        a,
                        s,
                        x["n"],
                        x["access"],
                        x["hit"],
                        x["good"],
                        x["upper"],
                        y["hit"],
                        z["hit"],
                        x["harm"] + y["harm"] + z["harm"],
                    ]
                )
        table(
            "Route/Lines/Access/Hit/Good/Upper/Supplied/Informed/Term/Actions/Harm/Minority/"
            "Pending/Invented/Needless/Disputed request/Stable of 24/Failed",
            rows,
        )
        print("\n### Mean rank and resource totals, then consensus-only sensitivity")
        table("Arm/First/Earlier harm/USD/Seconds/Positives/Good/Upper/Controls/Alerts", extra)
        print("\n### Mask minus direct Astra, percentage points")
        rows = []
        for route in ("screen70", "screen50"):
            for m in ("lines", "good", "upper"):
                r = data[f"{family}|{route}|paired-{m}"]
                rows.append(
                    [
                        route,
                        m,
                        *[round(100 * r[k], 1) for k in ("mean", "lo", "hi")],
                        r["wins"],
                        r["ties"],
                        r["losses"],
                        r["sign_p"],
                    ]
                )
        table("Mask/Endpoint/Mean/Low/High/Higher/Equal/Lower/Sign p", rows)
        print("\n### Overlapping subsets")
        table("Arm/Subset/N/Access/Hit/Good/Upper/Supplied/Informed/Harm", slices)


if __name__ == "__main__":
    render()
