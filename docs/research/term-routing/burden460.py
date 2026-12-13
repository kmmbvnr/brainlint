"""Exploratory counts beyond the keyed line, per reading or action as marked."""

import json
from collections import Counter, defaultdict

from score460 import HERE, ROUTES, SEEDS, admit, entries, measure


def audit():
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    raw = {(c["case"], a, k): r for c, a, k, r in entries()}
    totals = defaultdict(Counter)
    for c, a, k, d in entries():
        cli = raw[c["case"], "cli", k]
        if a == "cli" and c["gap"]:
            print(
                c["case"],
                k,
                cli["screens"][2]["LOD003"],
                3 in cli["selected"],
                3 in admit(cli["screens"], 0.50),
            )
        for route in [a, *ROUTES[-2:]] if a == "gpt-6-astra" else [a]:
            f = d["findings"]
            if route.startswith("screen"):
                lines = admit(cli["screens"], int(route[-2:]) / 100)
                f = [x for x in f if x["line"] in lines]
            r = totals[c["family"], route]
            if not c["gap"]:
                r[c["variant"]] += bool(f)
                r[c["variant"] + "Term"] += any(x["rule"] == "LOD003" for x in f)
            for x in f:
                v = measure(c, dict(d, findings=[x]), votes)
                r["credit"] += v["good"]
                if v["term"]:
                    r.update({i: v[i] for i in ("harm", "unsupported", "needless", "pending")})
    for key, counts in totals.items():
        print(*key, dict(counts))


if __name__ == "__main__":
    audit()
