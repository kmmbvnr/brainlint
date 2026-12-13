"""Record one uncached shipped CLI arm for both gate policies."""

import contextlib
import io
import json
import os
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from panel453 import HERE, cases, encode

from brainlint import cli, llm

# isort: split
from meter import Ledger, Meter
from panel import digest

CAP = 6_000_000
ARMS = ["cli"]


def production(client, c, folder, replay=None, enabled=True):
    doc = folder / "text.txt"
    cfg = folder / "config.yaml"
    rec = folder / "recording.json"
    doc.write_text("\n".join(c["lines"]) + "\n")
    cfg.write_text(
        encode(
            dict(
                lang=c["lang"],
                llm=dict(resolution_notices=enabled),
                concepts={"background": c["reader"]["prior"]},
                personas=[
                    dict(
                        id="target",
                        audience="primary",
                        stereotype=c["reader"]["stereotype"],
                        goal=c["reader"]["goal"],
                        load_ceiling=3,
                        informativeness_floor=0,
                        overlay={"background": 3},
                    )
                ],
            )
        )
    )
    args = ["check", str(doc), "--config", str(cfg), "--format", "json", "--decider", "luna"]
    if replay is None:
        args += ["--record", str(rec)]
    else:
        rec.write_text(encode(replay))
        args += ["--backend", "replay", "--fixtures", str(rec)]
    trace = []
    states = []
    original = cli.lint

    def capture(*a, **kw):
        result = original(*a, **kw)
        state = result.analysis.to_dict()
        states.append(digest(encode([state["sentences"], state["reader_outcomes"]])))
        for step in result.analysis.steps:
            decision = step.personas[0].decision
            trace.append(
                dict(withdrawn=decision.withdrawn, signals=[s.rule_id for s in decision.signals])
            )
        return result

    os.environ["BRAINLINT_CACHE"] = str(folder / "cache")
    with (
        patch.object(cli, "lint", capture),
        patch.object(llm, "make_openai_client", lambda *_a, **_kw: client),
        contextlib.redirect_stdout(io.StringIO()) as buf,
    ):
        rc = cli.main(args)
    if rc not in (0, 1):
        raise RuntimeError("CLI error")
    if len(trace) != len(c["lines"]):
        raise ValueError("Sentence alignment changed")
    data = json.loads(buf.getvalue())
    notes = []
    ordinary = []
    for f in data["diagnostics"]:
        if f["metrics"].get("resolution_notice"):
            assert f["severity"] == "info"
            m = f["metrics"]
            notes.append(
                dict(
                    rule=f["rule_id"],
                    line=f["line"],
                    later=m["resolution_line"],
                    move=bool(m["edit"]),
                    message=f["message"],
                )
            )
        else:
            ordinary.append(dict(f, path="text.txt"))
    assert rc == int(bool(ordinary))
    recording = json.loads(rec.read_text())
    recording["source"] = "text.txt"
    return dict(
        notes=notes,
        baseline=digest(encode([ordinary, trace, states])),
        trace=trace,
        recording=recording,
    )


class Timed(Meter):
    def __init__(self, *args):
        super().__init__(*args)
        self.extra = []

    def post(self, path, **kwargs):
        if kwargs["body"]["questions"][0]["name"] != "interrupts":
            return super().post(path, **kwargs)
        before = len(self.calls)
        start = time.monotonic()
        r = super().post(path, **kwargs)
        assert len(self.calls) == before + 1
        self.extra.append([before, time.monotonic() - start])
        return r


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


def worker(job):
    import openai

    name, c, _a, _ = job
    folder = HERE / "raw"
    ledger = Ledger(folder / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=90) as sdk, tempfile.TemporaryDirectory() as tmp:
        meter = Timed(sdk, ledger, name)
        t = time.monotonic()
        data = production(meter, c, Path(tmp))
        data.update(seconds=time.monotonic() - t, calls=meter.calls, extra=meter.extra)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(data))
        return name, data.get("error"), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        ledger = Ledger(HERE / "raw/cost.sqlite", CAP)
        todo = [j for j in jobs() if not (HERE / "raw" / f"{j[0]}.json").exists()]
        random.Random(453).shuffle(todo)
        with ProcessPoolExecutor(20) as pool:
            for i, f in enumerate(as_completed([pool.submit(worker, j) for j in todo]), 1):
                name, error, total = f.result()
                if error or i % 25 == 0 or i == len(todo):
                    print(i, name, error, total, flush=True)
