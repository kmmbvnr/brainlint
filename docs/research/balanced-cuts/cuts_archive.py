"""Reconstruct the predeclared matrix. Reject missing, surplus or mispriced calls."""

import argparse
import gzip
import json
import math
import re

from compare_cuts import CAP, HERE, jobs, verify
from cuts_panel import encode
from meter import RATES


def write(folder, archive):
    with (
        archive.open("xb") as out,
        gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as stream,
    ):
        for name, *_ in jobs():
            data = (folder / f"{name}.json").read_text()
            if re.search(r"sk-[a-zA-Z0-9_-]{20,}|/Users/|/private/|OPENAI_API_KEY|Bearer ", data):
                raise ValueError(name)
            stream.write((encode([name, json.loads(data)]) + "\n").encode())


def restore(archive, folder):
    folder.mkdir()
    with gzip.open(archive, "rt") as stream:
        for (expected, *_), text in zip(jobs(), stream, strict=True):
            name, data = json.loads(text)
            if name != expected:
                raise ValueError(expected)
            with (folder / f"{name}.json").open("x") as out:
                out.write(encode(data))


def check(folder):
    verify()
    amount = 0
    requests = 0
    if {x.stem for x in folder.glob("*.json")} != {j[0] for j in jobs()}:
        raise ValueError("Job coverage")
    for name, _c, _task, _line, arm, _k in jobs():
        data = json.loads((folder / f"{name}.json").read_text())
        if not data["calls"] or data.get("error") not in (None, "malformed"):
            raise ValueError(name)
        for usage in data["calls"]:
            model = usage["model"]
            if model != ("gpt-6-luna" if arm == "cli" else arm):
                raise ValueError(name)
            inp, out = RATES[model]
            cost = (usage["input"] + 0.25 * usage["written"]) * inp + usage["output"] * out
            if not math.isclose(cost / 1e6, usage["upper_usd"]):
                raise ValueError(name)
            amount += cost
            requests += 1
    if amount > CAP:
        raise ValueError("Cost exceeded")
    return requests, amount / 1e6


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", action="store_true")
    path = HERE / "observations.jsonl.gz"
    if parser.parse_args().pack:
        print(check(HERE / "raw"))
        write(HERE / "raw", path)
    else:
        restore(path, HERE / "raw")
        print(check(HERE / "raw"))
