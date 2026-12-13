"""Study-only interventions on the shipped reader, isolated per worker process."""

import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from inputs440 import HERE, cases, digest, encode
from meter import Ledger, Meter
from run import direct, production

from brainlint.backends import ExtractionContext
from brainlint.models import ReaderState
from brainlint.reader_decider import LunaDecider

ARMS = ("cli", "reset", "current", "neutral", "shuffle", "gpt-6-luna", "gpt-6-astra")
CAP = 16_000_000


def jobs():
    for c in cases():
        for a in ARMS:
            for k in range(3):
                yield f"{c['case']}-{a}-{k}", c, a, k


def verify():
    for name in ("original.sha256", "run.sha256"):
        for line in (HERE / name).read_text().splitlines():
            h, p = line.split()
            if digest((HERE / p).read_text()) != h:
                raise ValueError(p)


def profile(c, arm):
    r = c["reader"].copy()
    if arm == "shuffle":
        # Exchange families at the same language, rule and knowledge stratum.
        partner = str(int(c["topic"]) ^ 4)
        r["prior"] = next(
            x["reader"]["prior"]
            for x in cases()
            if x["topic"] == partner and x["rule"] == c["rule"] and x["known"] == c["known"]
        )
    if arm == "neutral":
        r = dict(stereotype="—", goal="", prior="")
    return r


def check_input(p, c, arm):
    r = profile(c, arm)
    reader = p["reader"]
    assert reader == dict(
        stereotype=r["stereotype"],
        goal=r["goal"],
        explicit_known=[r["prior"]] if r["prior"] else [],
        explicit_heard_of_only=[],
        explicit_unknown=[],
        active_misconceptions=[],
    )
    assert not any(
        p.get(key)
        for key in (
            "table_row",
            "section_heading",
            "code_before",
            "code_after",
            "code_after_sentence",
        )
    )
    i = c["lines"].index(p["current_sentence"])
    expected = [] if arm == "current" else [f"s{j}: {s}" for j, s in enumerate(c["lines"][:i], 1)]
    if "earlier_prefix" in p:
        assert p["earlier_prefix"] == expected
        assert not any(
            key in p
            for key in ("immediate_next_sentences", "section_after_sentence", "earlier_context")
        )
        if arm in ("reset", "current"):
            assert not any(
                p.get(key) for key in ("taught_so_far", "recent_stumbles", "already_flagged_terms")
            )
    else:
        assert p["earlier_context"] == expected
        if arm == "current":
            assert not p["immediate_next_sentences"] and not p.get("section_after_sentence")


class Audit(Meter):
    def __init__(self, client, ledger, name, c, arm):
        super().__init__(client, ledger, name)
        self.c, self.arm, self.inputs = c, arm, []

    def call(self, params, request, decisions):
        if self.arm.startswith("gpt"):
            assert json.loads(params["input"][-1]["content"]) == dict(
                reader=self.c["reader"], text=[list(x) for x in enumerate(self.c["lines"], 1)]
            )
        else:
            raw = params["input"] if decisions else params["input"][-1]["content"]
            p = json.loads(raw)
            check_input(p, self.c, self.arm)
            self.inputs.append(p)
        return super().call(params, request, decisions)


def pipeline(client, c, arm, folder, replay=None):
    decide, finalize, write = LunaDecider.decide, LunaDecider.finalize, Path.write_text
    incremental = []

    def step(self, sentence, extraction, persona, state):
        if arm in ("reset", "current"):
            for field in (
                "_taught",
                "_taught_records",
                "_addressed_records",
                "_misconceptions",
                "_stumbles",
                "_open_questions_final",
                "_reported_lod003",
                "_last_section",
                "_seen_sentences",
            ):
                getattr(self, field).clear()
            state = ReaderState.from_persona(persona)
            self.prepare_step(
                sentence,
                ExtractionContext(
                    self.config.lang, () if arm == "current" else self._context.read_so_far, (), ()
                ),
            )
        d = decide(self, sentence, extraction, persona, state)
        incremental.append([v.rule_id for v in d.candidates])
        return d

    def finish(self, steps, config, **kwargs):
        if arm == "current":
            for s in steps:
                finalize(self, [s], config)
        else:
            finalize(self, steps, config, **kwargs)

    def config(path, data, *args, **kwargs):
        if path == folder / "config.yaml" and arm == "neutral":
            obj = json.loads(data)
            obj["concepts"] = {}
            obj["personas"][0]["overlay"] = {}
            data = encode(obj)
        return write(path, data, *args, **kwargs)

    with (
        patch.object(LunaDecider, "decide", step),
        patch.object(LunaDecider, "finalize", finish),
        patch.object(Path, "write_text", config),
    ):
        data = production(client, dict(c, reader=profile(c, arm)), folder, replay)
    return dict(data, incremental=incremental)


def worker(job):
    import openai

    name, c, arm, _ = job
    folder = HERE / "raw"
    ledger = Ledger(folder / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=60) as sdk, tempfile.TemporaryDirectory() as tmp:
        meter = Audit(sdk, ledger, name, c, arm)
        start = time.monotonic()
        try:
            data = (
                direct(meter, arm, c)
                if arm.startswith("gpt")
                else pipeline(meter, c, arm, Path(tmp))
            )
        except Exception as e:
            data = dict(error=type(e).__name__)
        data.update(seconds=time.monotonic() - start, calls=meter.calls, inputs=meter.inputs)
        with (folder / f"{name}.json").open("x") as f:
            f.write(encode(data))
        return name, data.get("error"), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        assert __debug__
        folder = HERE / "raw"
        folder.mkdir(exist_ok=True)
        Ledger(folder / "cost.sqlite", CAP)
        pending = [j for j in jobs() if not (folder / f"{j[0]}.json").exists()]
        random.Random(440).shuffle(pending)
        with ProcessPoolExecutor(18) as pool:
            work = [pool.submit(worker, j) for j in pending]
            for i, f in enumerate(as_completed(work), 1):
                name, error, total = f.result()
                if error or i % 25 == 0 or i == len(work):
                    print(i, name, error, total, flush=True)
                if error and error != "invalid output":
                    for future in work:
                        future.cancel()
                    raise RuntimeError(name)
