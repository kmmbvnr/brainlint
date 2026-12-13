"""Freeze CLI proposals, then intervene only on the repair contract."""

import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from panel451 import HERE, cases, encode

# isort: split
from meter import Ledger, Meter
from panel import digest
from run import ARMS, direct, production

CAP = 14_000_000
CONTRACTS = {
    "write": "Give a concrete insertion that supplies the missing premise "
    "or directly glosses the term.",
    "ask": "Supply the premise or gloss only if supported by the passage "
    "or verified note. Otherwise ask the author for the exact missing "
    "information. Never guess.",
}
BASE = """You are revising the edit for a fixed diagnosis. Return only the
smallest author-facing edit, in the passage language. The diagnosis is a proposal,
not evidence. If unnecessary, return KEEP. """


def verify():
    for filename in ("original.sha256", "run.sha256"):
        for line in (HERE / filename).read_text().splitlines():
            h, p = line.split()
            if digest((HERE / p).read_text()) != h:
                raise ValueError(p)


def detect():
    for c in cases():
        for a in ARMS:
            for k in range(3):
                yield f"{c['case']}-{a}-{k}", c, a, k, None


def repairs(folder):
    for name, c, a, k, _ in detect():
        if a != "cli":
            continue
        row = json.loads((folder / f"{name}.json").read_text())
        for i, f in enumerate(row["findings"]):
            if f["rule"] not in ("LOD002", "LOD003"):
                continue
            for source in (False, True):
                for arm in CONTRACTS:
                    yield f"{name}-{i}-{int(source)}-{arm}", c, arm, k, (i, source, f)


def prompt(c, f, source, arm):
    payload = dict(
        reader=c["reader"],
        text=c["lines"],
        line=f["line"],
        rule=f["rule"],
        reason=f["reason"],
        verified_note=c["source"] if source else "",
    )
    return dict(
        model="gpt-6-luna",
        store=False,
        max_output_tokens=500,
        reasoning=dict(effort="low"),
        input=[
            dict(role="system", content=BASE + CONTRACTS[arm]),
            dict(role="user", content=encode(payload)),
        ],
    )


def task(job):
    import openai

    name, c, a, _k, extra = job
    folder = HERE / "raw"
    ledger = Ledger(folder / "cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=90) as sdk, tempfile.TemporaryDirectory() as d:
        meter = Meter(sdk, ledger, name)
        start = time.monotonic()
        if extra:
            _i, source, f = extra
            params = prompt(c, f, source, a)
            res = meter.responses.create(**params)
            edit = res.output_text.strip()
            data = dict(
                findings=[dict(f, edit=edit)] if edit else [], request=digest(encode(params))
            )
            if not edit or res.status != "completed":
                data = dict(error="incomplete", findings=[])
        elif a == "cli":
            data = production(meter, c, Path(d))
        else:
            data = direct(meter, a, c)
        data.update(seconds=time.monotonic() - start, calls=meter.calls)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(data))
        return name, data.get("error"), ledger.total()


def frozen(folder):
    return "".join(
        digest((folder / f"{name}.json").read_text()) + " " + name + "\n" for name, *_ in detect()
    )


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        folder = HERE / "raw"
        Ledger(folder / "cost.sqlite", CAP)
        with ProcessPoolExecutor(16) as pool:
            for stage in (detect(), repairs(folder)):
                jobs = list(stage)
                random.Random(451).shuffle(jobs)
                pending = [
                    pool.submit(task, j) for j in jobs if not (folder / f"{j[0]}.json").exists()
                ]
                for i, future in enumerate(as_completed(pending), 1):
                    name, error, total = future.result()
                    if error or i % 20 == 0 or i == len(pending):
                        print(len(jobs), i, name, error, total, flush=True)
                path = HERE / "locations.sha256"
                if not path.exists():
                    with path.open("x") as out:
                        out.write(frozen(folder))
                assert path.read_text() == frozen(folder)
