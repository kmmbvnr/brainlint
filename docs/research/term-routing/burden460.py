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


def trace():
    import tempfile
    from pathlib import Path
    from unittest.mock import patch

    from run460 import shipped
    from score460 import proposal

    from brainlint.reader_decider import LunaDecider

    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    counts = Counter()
    decide = LunaDecider.decide
    for c, a, _, d in entries():
        if a != "cli" or not c["gap"]:
            continue
        rules = []

        def diagnostic(self, *args, record=rules, **kwargs):
            decision = decide(self, *args, **kwargs)
            record.append([x.rule_id for x in decision.candidates])
            return decision

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(LunaDecider, "decide", diagnostic),
        ):
            replay = shipped(None, c, Path(folder), d["recording"])
        assert replay["findings"] == d["findings"]
        target = [f for f in d["findings"] if f["line"] == 3]
        counts.update(
            access=3 in d["selected"],
            proposed="LOD003" in rules[2],
            delivered=any(f["rule"] == "LOD003" for f in target),
            any_hit=bool(target),
        )
        any_label = [dict(f, rule="LOD003") for f in target]
        # Score the original masked text. Labels are hidden from judges.
        for f, g in zip(target, any_label, strict=True):
            assert proposal(c, f) == proposal(c, g)
        r = measure(c, dict(d, findings=any_label), votes)
        counts.update(good=r["good"], harm=r["harm"])
    print(dict(counts))


if __name__ == "__main__":
    audit()
    trace()
