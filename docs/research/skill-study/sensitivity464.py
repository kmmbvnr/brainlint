"""Original judge subset and replacement comparison on identical masked proposals."""

import json
from collections import Counter, defaultdict

from audit464 import HERE, RAW, check, load
from host464 import jobs
from judge464 import packs, valid
from report464 import ARMS, table
from score464 import item_id, measure


def sensitivity(folder, votes, links):
    print("# Second-judge sensitivity")
    original = {}
    strict = set()
    for i, p in enumerate(packs(folder, 947)[:42]):
        for attempt in range(6):
            try:
                rows = valid(load(folder, f"vote-947-{i}-{attempt}")["raw"], p)
            except (ValueError, KeyError, AssertionError, TypeError):
                continue
            for v in rows:
                original[v["id"]] = v
                if attempt < 3:
                    strict.add(v["id"])
            break
    for ids, group in ((strict, "original"), (set(original), "with recovered packets")):
        print("\n##", group, len(ids), "unique proposals")
        cells = defaultdict(Counter)
        for name, c, a, _ in jobs():
            d = load(folder, name)
            for arm, f in [(a, d["findings"])] + (
                [(a + "0", d["before"])] if "before" in d else []
            ):
                keep = [x for x in f if item_id(947, c, x) in ids]
                for judge, results in (("Qwen", votes | original), ("Haiku", votes)):
                    cells[arm, judge].update(measure(c, keep, results, links))
        fields = "alerts diagnosed useful benefit harm pending found fixed"
        table(
            "Arm Partner " + fields,
            [
                [a, j, *[cells[a, j][k] for k in fields.split()]]
                for a in ARMS
                for j in ("Qwen", "Haiku")
            ],
        )


if __name__ == "__main__":
    votes, _, _ = check(RAW, False)
    sensitivity(RAW, votes, json.loads((HERE / "links.json").read_text()))
