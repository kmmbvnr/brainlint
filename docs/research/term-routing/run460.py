"""Capture shipped screen decisions without changing them. Apply masks only offline."""

import copy
import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from terms460 import HERE, cases, encode

# isort: split
import run
from meter import Ledger, Meter
from panel import digest

from brainlint.goals import DecisionsBackend
from brainlint.reader_decider import LunaDecider

CAP = 12_000_000
ARMS = ("cli", "gpt-6-luna", "gpt-6-astra")
INSTRUCTION = """Read the numbered document for the stated reader. Their prior is reliable.
Report only unexplained terms required to complete the task. Use LOD003
at the first blocked use. Explain why and give the smallest safe edit in
the passage language. Give a concise definition for a standard meaning
when certain. For local conventions or uncertain meanings ask the author
for the missing detail. Never invent facts. Return findings in reading
order or an empty list if no change is needed."""


def verify():
    for file in ("original.sha256", "run.sha256"):
        for line in (HERE / file).read_text().splitlines():
            h, p = line.split()
            if digest((HERE / p).read_text()) != h:
                raise ValueError(p)


def jobs():
    for c in cases():
        for arm in ARMS:
            for k in range(3):
                yield f"{c['case']}-{arm}-{k}", c, arm, k


def direct(client, c, arm):
    schema = copy.deepcopy(run.SCHEMA)
    fields = schema["properties"]["findings"]["items"]["properties"]
    fields["rule"]["enum"] = ["LOD003"]
    with (
        patch.object(run, "PROMPT", INSTRUCTION),
        patch.object(run, "FIELDS", fields),
        patch.object(run, "SCHEMA", schema),
    ):
        return run.direct(client, arm, c)


def shipped(client, c, path, replay=None):
    answers = DecisionsBackend.answers
    stage = LunaDecider._call_stage2
    screens = []
    selected = []

    def observe(self, body, names, description):
        v = answers(self, body, names, description)
        if "stumble" in names:
            p = json.loads(body["input"])
            assert p["current_sentence"] == c["lines"][len(screens)]
            assert not p["reader"]["explicit_unknown"] and not p["reader"]["active_misconceptions"]
            screens.append(v)
        return v

    def trace(self, payload, *args, **kwargs):
        selected.append(c["lines"].index(payload["current_sentence"]) + 1)
        return stage(self, payload, *args, **kwargs)

    with (
        patch.object(DecisionsBackend, "answers", observe),
        patch.object(LunaDecider, "_call_stage2", trace),
    ):
        r = run.production(client, c, path, replay)
    assert len(screens) == 3
    assert selected == admit(screens, 0.70)
    return dict(r, screens=screens, selected=selected)


def admit(screens, threshold):
    return [
        i
        for i, p in enumerate(screens, 1)
        if any(
            (v or 0) >= {"LOD003": threshold, "LOD002": 0.50}.get(label, 0.70)
            for label, v in p.items()
        )
    ]


def worker(job):
    import openai

    name, c, a, _ = job
    folder = HERE / "raw"
    ledger = Ledger(folder / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=90) as sdk, tempfile.TemporaryDirectory() as tmp:
        meter = Meter(sdk, ledger, name)
        t = time.monotonic()
        row = shipped(meter, c, Path(tmp)) if a == "cli" else direct(meter, c, a)
        row.update(seconds=time.monotonic() - t, calls=meter.calls)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(row))
        return name, row.get("error"), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        assert __debug__
        ledger = Ledger(HERE / "raw/cost.sqlite", CAP)
        todo = [j for j in jobs() if not (HERE / "raw" / f"{j[0]}.json").exists()]
        random.Random(460).shuffle(todo)
        with ProcessPoolExecutor(16) as pool:
            for i, f in enumerate(as_completed([pool.submit(worker, j) for j in todo]), 1):
                name, error, total = f.result()
                if error or i % 25 == 0 or i == len(todo):
                    print(i, name, error, total, flush=True)
