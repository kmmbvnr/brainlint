"""Mask consecutive blocks of the randomized schedule as each block finishes."""

import argparse
import json
import random
from pathlib import Path

from actions import SEEDS, jobs, pack, proposal, ratings
from panel import HERE, digest, encode
from run import verify


def blocks(raw, size=240):
    schedule = list(jobs())
    random.Random(438).shuffle(schedule)
    seen = set()
    for start in range(0, len(schedule), size):
        fresh = {}
        for name, c, _arm, _rep in schedule[start : start + size]:
            p = raw / f"{name}.json"
            if not p.exists():
                return
            row = json.loads(p.read_text())
            if "error" in row:
                raise ValueError(name)
            for f in row["findings"]:
                item = proposal(c, f)
                key = encode(item)
                if key not in seen:
                    fresh[key] = item
                    seen.add(key)
        yield {
            s: dict(sorted((digest(str(s) + k)[:16], v) for k, v in fresh.items())) for s in SEEDS
        }


def prepare(folder, collect=False):
    hashes = {}
    ballots = {s: {} for s in SEEDS}
    for i, group in enumerate(blocks(HERE / "raw"), 1):
        for seed, items in group.items():
            p = folder / f"edits-{seed}-{i}.jsonl"
            text = "".join(encode([k, v]) + "\n" for k, v in items.items())
            if not collect and not p.exists():
                with p.open("x") as out:
                    out.write(text)
            if p.read_text() != text:
                raise ValueError(p.name)
            hashes[p.name] = digest(text)
            if collect:
                votes = json.loads((folder / f"ratings-{seed}-{i}.json").read_text())
                ballots[seed].update(ratings(votes, items))
        print(i, len(group[SEEDS[0]]))
    if collect:
        if len(hashes) != 30:
            raise ValueError("Incomplete panel")
        for seed, answers in ballots.items():
            ratings(answers, pack(HERE / "raw", seed))
            (HERE / f"ratings-{seed}.json").write_text(encode(answers) + "\n")
        (HERE / "batches.sha256").write_text("".join(f"{v}  {k}\n" for k, v in hashes.items()))
    return hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    verify("run.sha256")
    args.folder.mkdir(exist_ok=True)
    print(digest(encode(prepare(args.folder, args.collect))))
