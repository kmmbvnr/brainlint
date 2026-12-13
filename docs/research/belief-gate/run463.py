"""Record one uncached shipped CLI arm for both gate policies."""

import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from gate463 import HERE, cases, encode

# isort: split
from meter import Ledger, Meter
from panel import digest

CAP = 2_000_000
ARMS = ["cli"]
sys.path.insert(0, str(HERE.parent / "focused-rules"))
from run458 import shipped  # noqa: E402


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
        meter = Meter(sdk, ledger, name)
        t = time.monotonic()
        data = shipped(meter, c, Path(tmp))
        data.update(seconds=time.monotonic() - t, calls=meter.calls)
        with (folder / f"{name}.json").open("x") as out:
            out.write(encode(data))
        return name, data.get("error"), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        ledger = Ledger(HERE / "raw/cost.sqlite", CAP)
        todo = [j for j in jobs() if not (HERE / "raw" / f"{j[0]}.json").exists()]
        random.Random(463).shuffle(todo)
        with ProcessPoolExecutor(16) as pool:
            for i, f in enumerate(as_completed([pool.submit(worker, j) for j in todo]), 1):
                name, error, total = f.result()
                if error or i % 25 == 0 or i == len(todo):
                    print(i, name, error, total, flush=True)
