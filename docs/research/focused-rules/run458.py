"""Same text, reader, model, token cap and instructions except for rule selection."""

import copy
import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from focused458 import HERE, cases, encode

# isort: split
import run
from meter import Ledger, Meter
from panel import digest
from run import SCHEMA, direct, production

CAP = 18_000_000
RULES = {
    "MIS001": "A claim conflicts with an explicit reader belief without a "
    "connecting correction. A direct explanation of the exception suffices. "
    "Without a supplied belief do not flag.",
    "REF001": "A reference requires an antecedent the reader cannot identify from the "
    "passage or stated prior. Allow recoverable referents.",
}
INSTRUCTION = """Read the numbered document for this reader. Prior is reliable.
A belief can be mistaken and is not evidence. Identify only real blockers
under the allowed rules listed below. Use the first affected line,
in delivery order. Explain why and give a minimal safe edit in the
passage language. Request missing evidence rather than inventing facts.
Return an empty list for silence.
"""
ARMS = ["cli"] + [f"{model}-{mode}" for model in ("luna", "astra") for mode in ("joint", *RULES)]


def verify():
    for file in ("original.sha256", "run.sha256"):
        for line in (HERE / file).read_text().splitlines():
            h, p = line.split()
            if digest((HERE / p).read_text()) != h:
                raise ValueError(p)


def jobs():
    for c in cases():
        for a in ARMS:
            for k in range(3):
                yield f"{c['case']}-{a}-{k}", c, a, k


def standalone(client, c, a):
    model, mode = a.split("-")
    rules = RULES if mode == "joint" else {mode: RULES[mode]}
    schema = copy.deepcopy(SCHEMA)
    schema["properties"]["findings"]["items"]["properties"]["rule"]["enum"] = list(rules)
    with (
        patch.object(run, "PROMPT", INSTRUCTION + encode(rules)),
        patch.object(run, "SCHEMA", schema),
        patch.object(run, "FIELDS", schema["properties"]["findings"]["items"]["properties"]),
    ):
        return direct(client, "gpt-6-" + model, c)


def shipped(client, c, folder, replay=None):
    original = Path.write_text

    def write(path, data, *args, **kw):
        if path == folder / "config.yaml" and c["reader"]["belief"]:
            cfg = json.loads(data)
            cfg["personas"][0]["misconceptions"] = [
                dict(id="expectation", text=c["reader"]["belief"])
            ]
            data = encode(cfg)
        return original(path, data, *args, **kw)

    with patch.object(Path, "write_text", write):
        return production(client, c, folder, replay)


def worker(job):
    import openai

    name, c, a, _ = job
    folder = HERE / "raw"
    ledger = Ledger(folder / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=90) as sdk, tempfile.TemporaryDirectory() as tmp:
        meter = Meter(sdk, ledger, name)
        t = time.monotonic()
        data = shipped(meter, c, Path(tmp)) if a == "cli" else standalone(meter, c, a)
        data.update(seconds=time.monotonic() - t, calls=meter.calls)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(data))
        return name, data.get("error"), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        ledger = Ledger(HERE / "raw/cost.sqlite", CAP)
        todo = [j for j in jobs() if not (HERE / "raw" / f"{j[0]}.json").exists()]
        random.Random(458).shuffle(todo)
        with ProcessPoolExecutor(16) as pool:
            for i, f in enumerate(as_completed([pool.submit(worker, j) for j in todo]), 1):
                name, error, total = f.result()
                if error or i % 25 == 0 or i == len(todo):
                    print(i, name, error, total, flush=True)
