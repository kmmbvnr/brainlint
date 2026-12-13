"""Restore, verify and replay the frozen study without network access."""

import gzip
import json
import math
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

import guide
import host470
from guide import encode
from host470 import HERE, RAW
from study470 import JUDGES, ballot, jobs, marks, masked, packs, verify

from audit464 import replay as replay_cli  # isort: skip

ARCHIVE = HERE / "observations.jsonl.gz"


def read(folder, k):
    return json.loads((folder / (k + ".json")).read_text())


def unpack(folder):
    folder.mkdir()
    with gzip.open(ARCHIVE, "rt") as rows:
        for row in rows:
            name, value = json.loads(row)
            assert re.fullmatch("[A-Za-z0-9-]+", name)
            with (folder / (name + ".json")).open("x") as f:
                f.write(encode(value))


def replay(c, a, d, full):
    if a == "A":
        if full:
            replay_cli(c, a, d)
        return
    for r in d["calls"]:
        assert not r["error"] and list(r["model"]) == [host470.MODELS[a]]
    if a == "B":
        (r,) = d["calls"]

        def call(phase, q):
            assert phase == r["phase"] and q == r["input"]
            return r["output"]

        result = host470.run(c, a, call)
        assert all(d[k] == v for k, v in result.items())
        return
    state = guide.init(c["lines"], c["reader"])
    for step in d["steps"]:
        assert guide.prompt(state) == step["request"]
        guide.answer(state, step["reply"])
    assert all(state[k] == d[k] for k in state)
    assert d["complete"] == (guide.phase(state) == "done")
    assert all(r["input"] == "brainlint start" for r in d["calls"])
    # Reproduce every visible exchange, including rejected answers.
    state = guide.init(c["lines"], c["reader"])
    for request, response in d["trace"]:
        if request["command"] == "answer":
            try:
                guide.answer(state, request.get("reply"))
            except ValueError as exc:
                assert response == "Correct and retry. " + str(exc)
                continue
        if response.startswith("Done."):
            continue
        assert response == guide.prompt(state)
    assert state["steps"] == d["steps"]


def matches(folder):
    out = {}
    for k, fs in masked(folder).items():
        key = {i: [x, y] for i, x, y in marks(k)}
        for uid, f in fs.items():
            if f["line"] in key:
                out[uid] = dict(case=k, line=f["line"], needs=key[f["line"]], reason=f["reason"])
    return dict(sorted(out.items()))


def costs(a, d):
    if a in ("A", "votes"):
        for x in d["calls"]:
            inp, out = {"gpt-6-luna": (0.1, 0.5), "gpt-6-astra": (10, 50)}[x["model"]]
            total = (x["input"] + x.get("written", 0) * 0.25) * inp + x["output"] * out
            assert math.isclose(total / 1e6, x["upper_usd"])
        return sum(x["upper_usd"] for x in d["calls"]), sum(
            x["input"] + x["output"] for x in d["calls"]
        )
    for x in d["calls"]:
        assert math.isclose(sum(m["costUSD"] for m in x["model"].values()), x["usd"])
    return sum(x["usd"] for x in d["calls"]), sum(
        x["usage"][k]
        for x in d["calls"]
        for k in (
            "input_tokens",
            "output_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        )
    )


def audit(folder, full=False):
    verify()
    names = []
    totals = Counter()
    for k, c, a, _i in jobs():
        d = read(folder, k)
        names.append(k)
        replay(c, a, d, full)
        if a == "A":
            assert all(call["model"] == "gpt-6-luna" for call in d["calls"])
        totals[a] += costs(a, d)[0]
    votes = {}
    for s, model in JUDGES.items():
        votes[s] = {}
        for i, p in enumerate(packs(folder, s)):
            for t in range(3):
                name = f"vote-{s}-{i}-{t}"
                names.append(name)
                row = read(folder, name)
                totals["votes"] += costs("votes", row)[0]
                assert row["model"] == model
                try:
                    items = ballot(p, row["raw"])
                except (ValueError, AssertionError, KeyError):
                    continue
                for v in items:
                    assert v["id"] not in votes[s]
                    votes[s][v["id"]] = v
                break
            else:
                raise AssertionError(name)
    links = []
    for reader in (117, 829):
        data = read(HERE, f"links{reader}")
        assert set(data) == set(matches(folder)) and all(type(x) is bool for x in data.values())
        links.append(data)
    joint = {k: a and links[1][k] for k, a in links[0].items()}
    for smoke in ["smokeC", "smokeD"]:
        names.append(smoke)
        totals["smoke"] += costs(smoke[-1], read(folder, smoke))[0]
    for model in JUDGES.values():
        k = "quota-" + model
        names.append(k)
        limits, usage = read(folder, k)
        assert int(limits["x-ratelimit-remaining-requests"]) >= len(votes[319])
        assert int(limits["x-ratelimit-remaining-tokens"]) >= 2000000
        totals["smoke"] += (
            (usage["input_tokens"] + 5 * usage["output_tokens"])
            * (10 if model == "gpt-6-astra" else 0.1)
            / 1e6
        )
    assert sum(totals.values()) < 45
    return votes, joint, names, totals


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--match"]:
        print(encode(matches(RAW)))
    elif sys.argv[1:] == ["--pack"]:
        _, _, names, totals = audit(RAW, True)
        with gzip.open(ARCHIVE, "wt") as f:
            for k in names:
                print(encode([k, read(RAW, k)]), file=f)
        print(totals)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "raw"
            unpack(folder)
            print(audit(folder, True)[-1])
