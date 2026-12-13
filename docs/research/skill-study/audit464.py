"""Rebuild every skill request and ballot, then replay the shipped CLI offline."""

import gzip
import json
import math
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from docs464 import cases
from host464 import CAP, HERE, MODEL, RAW, encode, host, jobs, production, request, verify
from judge464 import QWEN, SEEDS, packs, valid
from score464 import item_id, marks

ARCHIVE = HERE / "observations.jsonl.gz"


def load(folder, name):
    return json.loads((folder / f"{name}.json").read_text())


def unpack(folder):
    folder.mkdir()
    with gzip.open(ARCHIVE, "rt") as stream:
        for line in stream:
            name, row = json.loads(line)
            assert re.fullmatch("[a-zA-Z0-9-]+", name)
            with (folder / f"{name}.json").open("x") as f:
                f.write(encode(row))


def replay(c, a, row):
    if a == "A":
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, BRAINLINT_OFFLINE="1"):
            actual = production(None, c, Path(tmp), row["recording"])
        assert all(actual[k] == row[k] for k in ("findings", "trace"))
        return
    history = iter(row["log"])

    def create(**kwargs):
        rec = next(history)
        assert rec["request"] == kwargs and rec["model"] == MODEL
        return SimpleNamespace(output_text=rec["output"], model=rec["model"])

    sdk = SimpleNamespace(responses=SimpleNamespace(create=create))
    log = []
    actual = host(c, a, lambda *args: request(sdk, log, *args))
    assert log == row["log"] and len(log) == len(row["calls"])
    assert all(row[k] == v for k, v in actual.items())


def masked(folder):
    out = {}
    for name, c, _, _ in jobs():
        data = load(folder, name)
        for f in data["findings"] + data.get("before", []):
            needs = {j: v for j, v in enumerate(marks(c)) if v[0] == f["line"]}
            if needs:
                out[item_id(SEEDS[0], c, f)] = dict(needs=needs, reason=f["reason"])
    return dict(sorted(out.items()))


def check(folder, full=True):
    verify()
    assert {c["case"]: list(marks(c)) for c in cases()} == json.loads(
        (HERE / "marks.json").read_text()
    )
    names = []
    stats = Counter()

    def collect(name, model=MODEL):
        row = load(folder, name)
        names.append(name)
        for call in row["calls"]:
            assert call["model"] == model
            i, o = (0.8, 4) if model == QWEN else (0.1, 0.5)
            cost = ((call["input"] + 0.25 * call.get("written", 0)) * i + call["output"] * o) / 1e6
            assert cost > 0 and math.isclose(cost, call["upper_usd"])
            stats.update(requests=1, usd=cost)
        return row

    for trial in "BCDq":
        collect("trial-" + trial, QWEN if trial == "q" else MODEL)
    for name, c, a, _ in jobs():
        row = collect(name)
        if full or a != "A":
            replay(c, a, row)
    from second464 import MODEL as second_model
    from second464 import parsed

    votes = {}
    stats.update(usd=0.0001226)  # tool-free Claude availability probe
    for seed in SEEDS:
        for i, payload in enumerate(packs(folder, seed)):
            if seed == 947:
                if i < 42:
                    for attempt in range(6):
                        trial = collect(f"vote-947-{i}-{attempt}", QWEN)
                        try:
                            valid(trial["raw"], payload)
                            break
                        except (ValueError, KeyError, AssertionError, TypeError):
                            stats.update(qwen_incomplete=1)
                    else:
                        raise ValueError(i)
                for index in range(3):
                    tag = f"second-{i}-{index}"
                    row = load(folder, tag)
                    names.append(tag)
                    if not row:
                        stats.update(transport_missing=1, reserved=0.12)
                        continue
                    assert row["model"] == second_model and 0 < row["usd"] <= 0.12
                    stats.update(requests=1, usd=row["usd"], second=row["usd"])
                    try:
                        answers = valid(parsed(row["raw"]), payload)
                        break
                    except (ValueError, KeyError, AssertionError, TypeError):
                        stats.update(malformed=1)
                else:
                    raise ValueError(i)
                for v in answers:
                    assert v["id"] not in votes
                    votes[v["id"]] = v
                continue
            for attempt in range(3):
                name = f"vote-{seed}-{i}-{attempt}"
                r = collect(name, QWEN if seed == SEEDS[1] else MODEL)
                try:
                    answers = valid(r["raw"], payload)
                except (ValueError, KeyError, AssertionError, TypeError):
                    stats.update(malformed=1)
                    continue
                if attempt >= 3:
                    stats.update(recovered=1)
                for v in answers:
                    assert v["id"] not in votes
                    votes[v["id"]] = v
                break
            else:
                raise ValueError(name)
    for line in (HERE / "rejections.jsonl").read_text().splitlines():
        event = json.loads(line)
        assert (
            event["status"] in (429, "timeout")
            and (event["job"] in names or event["job"] == "vote-947-42-0")
            and event["reserved"] > 0
        )
        stats.update(rejected=1, reserved=event["reserved"] / 1e6)
    assert stats["usd"] + stats["reserved"] <= CAP / 1e6
    return votes, names, stats


if __name__ == "__main__":
    if sys.argv[1:] == ["--match"]:
        print(encode(masked(RAW)))
    else:
        if not RAW.exists():
            unpack(RAW)
        votes, names, stats = check(RAW)
        print(len(votes), stats)
        if sys.argv[1:] == ["--pack"]:
            with (
                ARCHIVE.open("xb") as f,
                gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as stream,
            ):
                for name in names:
                    text = encode([name, load(RAW, name)])
                    assert not re.search(
                        r"sk-[a-zA-Z0-9_-]{20,}|/Users/|/private/|OPENAI_API_KEY|Bearer ", text
                    )
                    stream.write((text + "\n").encode())
