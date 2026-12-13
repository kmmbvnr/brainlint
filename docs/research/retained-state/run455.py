"""Expose the same target to a controlled history or no history."""

import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from memory455 import HERE, cases, encode

# isort: split
from meter import Ledger, Meter
from panel import digest
from run import direct, production

from brainlint.backends import ExtractionContext
from brainlint.models import Decision, ReaderState
from brainlint.reader_decider import LunaDecider

ARMS = ("cli", "window", "retained", "gpt-6-luna", "gpt-6-astra")
CAP = 14_000_000


def jobs():
    for c in cases():
        for a in ARMS:
            for k in range(3):
                yield f"{c['case']}-{a}-{k}", c, a, k


def verify():
    for name in ("original.sha256", "run.sha256"):
        for line in (HERE / name).read_text().splitlines():
            h, p = line.split()
            assert digest((HERE / p).read_text()) == h


def state_for(c, arm):
    if arm == "window":
        return [], []
    if c["variant"] == "weak":
        return [], [dict(sentence="s1", rule="LOD003", quote=c["term"])]
    return [c["term"] if c["variant"] == "early" else c["irrelevant"]], []


def pipeline(client, c, arm, folder, replay=None):
    decide, finalize = LunaDecider.decide, LunaDecider.finalize
    incremental = []

    def step(self, sentence, extraction, persona, state):
        if arm != "cli":
            if sentence.text != c["lines"][-1]:
                return Decision()
            self.prepare_step(
                sentence, ExtractionContext(c["lang"], self._context.read_so_far[-3:], (), ())
            )
            state = ReaderState.from_persona(persona)
            self._taught[persona.id], self._stumbles[persona.id] = state_for(c, arm)
        d = decide(self, sentence, extraction, persona, state)
        incremental.append([v.rule_id for v in d.candidates])
        return d

    def finish(self, steps, config, **kwargs):
        finalize(self, steps if arm == "cli" else steps[-4:], config, **kwargs)

    with patch.object(LunaDecider, "decide", step), patch.object(LunaDecider, "finalize", finish):
        data = production(client, c, folder, replay)
    return dict(data, incremental=incremental[-1])


class Capture(Meter):
    def __init__(self, client, ledger, name):
        super().__init__(client, ledger, name)
        self.inputs = []

    def call(self, params, request, decisions):
        raw = params["input"] if decisions else params["input"][-1]["content"]
        self.inputs.append(json.loads(raw))
        return super().call(params, request, decisions)


def audit(c, a, inputs):
    if a.startswith("gpt"):
        assert inputs == [
            dict(reader=c["reader"], text=[list(x) for x in enumerate(c["lines"], 1)])
        ]
        return None
    lines = c["lines"]
    screens = []
    for p in inputs:
        i = lines.index(p["current_sentence"])
        assert p["reader"]["explicit_known"] == [c["reader"]["prior"]]
        assert p["reader"]["goal"] == c["reader"]["goal"]
        if a != "cli":
            assert i == len(lines) - 1
        prefix = [f"s{j}: {v}" for j, v in enumerate(lines[:i], 1)]
        if a != "cli":
            prefix = prefix[-3:]
        if "earlier_prefix" in p:
            assert p["earlier_prefix"] == prefix and "immediate_next_sentences" not in p
            if a != "cli":
                assert (p["taught_so_far"], p["recent_stumbles"]) == state_for(c, a)
            if "enabled_rules" not in p:
                screens.append(p)
        else:
            assert p["earlier_context"] == prefix
            if a != "cli":
                assert not p["immediate_next_sentences"]
    assert len(screens) == (len(lines) if a == "cli" else 1)
    return screens[-1]


def exposure(c, left, right):
    x = audit(c, "window", left)
    y = audit(c, "retained", right)
    assert x != y and dict(y, taught_so_far=[], recent_stumbles=[]) == x


def worker(job):
    import openai

    name, c, a, _ = job
    folder = HERE / "raw"
    ledger = Ledger(folder / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=90) as sdk, tempfile.TemporaryDirectory() as tmp:
        meter = Capture(sdk, ledger, name)
        start = time.monotonic()
        row = direct(meter, a, c) if a.startswith("gpt") else pipeline(meter, c, a, Path(tmp))
        audit(c, a, meter.inputs)
        row.update(seconds=time.monotonic() - start, calls=meter.calls, inputs=meter.inputs)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(row))
        return name, row.get("error"), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        assert __debug__
        folder = HERE / "raw"
        Ledger(folder / "cost.sqlite", CAP)
        todo = [j for j in jobs() if not (folder / f"{j[0]}.json").exists()]
        random.Random(455).shuffle(todo)
        with ProcessPoolExecutor(16) as pool:
            future = [pool.submit(worker, j) for j in todo]
            for i, f in enumerate(as_completed(future), 1):
                name, error, total = f.result()
                if error or i % 20 == 0:
                    print(i, name, error, total, flush=True)
