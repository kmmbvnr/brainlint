"""Disjoint masked review packets in seeded schedule order."""

import json
import random
import sys

from score440 import HERE, SEEDS, encode, jobs, proposal, ratings, token, verify


def chunks(seed):
    schedule = list(jobs())
    random.Random(440).shuffle(schedule)
    seen = set()
    for index in range(0, len(schedule), 192):
        items = {}
        for name, c, _, _ in schedule[index : index + 192]:
            path = HERE / "raw" / f"{name}.json"
            if not path.exists():
                return
            for f in json.loads(path.read_text()).get("findings", []):
                item = proposal(c, f)
                key = token(seed, item)
                if key not in seen:
                    items[key] = item
                    seen.add(key)
        yield dict(sorted(items.items()))


if __name__ == "__main__":
    verify()
    for seed in SEEDS:
        results = {}
        for i, items in enumerate(chunks(seed), 1):
            p = HERE / "raw" / f"masked-{seed}-{i}.jsonl"
            p.write_text("".join(encode([k, v]) + "\n" for k, v in items.items()))
            votes = HERE / "raw" / f"votes-{seed}-{i}.json"
            if votes.exists():
                results.update(ratings(json.loads(votes.read_text()), items))
            print(seed, i, len(items), len(results))
        if i == 7 and len(results) == sum(map(len, chunks(seed))):
            (HERE / f"original-edits-{seed}.json").write_text(encode(results) + "\n")
        initial = HERE / f"original-edits-{seed}.json"
        base = json.loads(initial.read_text())
        corrections = json.loads((HERE / f"audit-{seed}.json").read_text())
        assert corrections.keys() <= base.keys()
        final = base if sys.argv[1:] == ["--initial"] else base | corrections
        (HERE / f"edits-{seed}.json").write_text(encode(final) + "\n")
