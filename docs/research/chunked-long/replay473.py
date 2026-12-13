"""Offline integrity checks and archive packing for #473."""

import gzip
import json
import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

from chunk473 import chunk_document
from study473 import (
    DOCS,
    HERE,
    MODEL,
    PROFILES,
    RAW,
    READERS,
    SEEDS,
    encode,
    intact,
    load,
    marks,
    masked,
    packets,
    request,
    source,
    tasks,
    validate,
    verify,
)

ARCHIVE = HERE / "observations.jsonl.gz"


def unpack(folder):
    folder.mkdir()
    with gzip.open(ARCHIVE, "rt", encoding="utf-8") as f:
        for s in f:
            name, content = json.loads(s)
            assert re.fullmatch("[A-Za-z0-9-]+", name)
            with (folder / (name + ".json")).open("x", encoding="utf-8") as out:
                out.write(encode(content))


def audit(folder):
    verify()
    names = []
    totals = Counter()
    votes = {}

    def get(name):
        names.append(name)
        return load(folder / (name + ".json"))

    for k, text in DOCS.items():
        lines = text.splitlines()
        assert len(lines) >= 500 and len(text.split()) >= 2500 and len(source(k)["lines"]) >= 300
        assert set(PROFILES[k]) == {"goal", "role"}
        assert marks(k), f"Missing shared first-reader marks for {k}"
        for r in READERS:
            d = load(HERE / f"first{r}.json")[k]
            needs = d["needs"]
            clean = d["clean"]
            assert len({x[0] for x in needs}) == len(needs)
            assert all(
                1 <= i <= len(lines) and cat in ["term", "step", "other"] and msg
                for i, cat, msg in needs
            )
            assert not clean or 1 <= clean[0] <= clean[1] <= len(lines)
    for k, a, i in tasks():
        d = get(f"{k}-{a}-{i}")
        assert list(d["model"]) == [MODEL]
        m = d["model"][MODEL]
        assert math.isclose(m["costUSD"], d["usd"], rel_tol=1e-4, abs_tol=1e-6)
        assert d["denied"] == 0
        if a in ("A", "B"):
            assert d["input"] == request(k, a)
            assert not d["error"] and d["turns"] == 1
            assert len(d["input"].encode()) + m["outputTokens"] + 4096 < m["contextWindow"]
            intact(d["output"])
        else:
            assert d["chunks"] == [list(c) for c in chunk_document(DOCS[k].splitlines())]
        totals[a] += d["usd"]
    for seed, model in SEEDS.items():
        votes[seed] = {}
        rate = 10 if seed == 428 else 0.1

        def price(usage, rate=rate):
            return (
                (
                    usage["input_tokens"]
                    + 0.25 * (usage["input_tokens_details"].get("cache_write_tokens") or 0)
                    + 5 * usage["output_tokens"]
                )
                * rate
                / 1e6
            )

        limits, usage = get("quota-" + model)
        totals["probe"] += price(usage)
        batches = packets(folder, seed)
        assert int(limits["x-ratelimit-remaining-requests"]) >= len(batches)
        for i, p in enumerate(batches):
            for j in range(3):
                row = get(f"vote-{seed}-{i}-{j}")
                assert row["model"] == model and math.isclose(
                    row["usd"], price(row["usage"]), rel_tol=1e-4, abs_tol=1e-6
                )
                totals[model] += row["usd"]
                try:
                    ballot = validate(p, row["raw"])
                except (ValueError, AssertionError, KeyError):
                    continue
                for v in ballot:
                    assert v["id"] not in votes[seed]
                    votes[seed][v["id"]] = v
                break
            else:
                raise AssertionError(i)
    assert sum(totals.values()) < 30.0
    links = [load(HERE / f"links{r}.json") for r in READERS]
    masks = masked(folder)
    merged = {}
    for k, g in masks.items():
        for t in links:
            assert set(t[k]) == set(g["proposals"])
            assert all(v == 0 or v in marks(k) for v in t[k].values())
        for uid in g["proposals"]:
            x, y = [t[k][uid] for t in links]
            merged[uid] = x if x == y else 0
    return votes, merged, names, totals


if __name__ == "__main__":
    if sys.argv[1:] == ["--pack"]:
        _, _, names, totals = audit(RAW)
        with gzip.open(ARCHIVE, "wt", encoding="utf-8") as out:
            for n in names:
                print(encode([n, load(RAW / (n + ".json"))]), file=out)
        print(totals)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "records"
            unpack(p)
            print(audit(p)[-1])
