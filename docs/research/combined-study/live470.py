"""Explicit live runner. Separate pools for programmatic, agent and judge calls."""

import json
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from guide import encode
from host470 import RAW, execute
from study470 import JUDGES, ballot, jobs, packs, params, verify

# isort: split
from host464 import Ledger, Meter, production  # isort: skip


def wrapper(job):
    name, c, a, i = job
    path = RAW / (name + ".json")
    if path.exists():
        return
    if a in "BCD":
        ledger = Ledger(RAW / "agent.db", 16_000_000)
        hold = ledger.reserve(name, a, 160000 if a == "B" else 480000)

        def save(calls):
            (RAW / (name + ".partial")).write_text(encode(calls))

        row = execute(c, a, 0.16, save)
        cost = sum(r["usd"] for r in row["calls"])
        ledger.settle(hold, cost * 1e6)
        if any(r["error"] for r in row["calls"]):
            raise RuntimeError(name + " host error")
    else:
        import openai

        ledger = Ledger(RAW / "api.db", 28_500_000)
        with openai.OpenAI(timeout=120, max_retries=0) as sdk, tempfile.TemporaryDirectory() as tmp:
            client = Meter(sdk, ledger, name)
            start = time.monotonic()
            if a == "A":
                row = production(client, c, Path(tmp))
                row["complete"] = True
            else:
                r = client.responses.create(**params(c, i))
                row = dict(raw=r.output_text, model=r.model)
            row.update(calls=client.calls, seconds=time.monotonic() - start)
    path.write_text(encode(row))
    print(name, row.get("complete"), round(ledger.total(), 4), flush=True)


def judge(job):
    name, p, a, seed = job
    for attempt in range(3):
        key = f"{name}-{attempt}"
        wrapper((key, p, a, seed))
        try:
            ballot(p, json.loads((RAW / (key + ".json")).read_text())["raw"])
            return
        except (AssertionError, ValueError, KeyError):
            pass
    raise RuntimeError(name)


if __name__ == "__main__":
    verify()
    _, flag, arms, workers = sys.argv
    assert flag == "--live"
    todo = [j for j in jobs() if j[2] in arms]
    if arms == "votes":
        todo = [
            (f"vote-{s}-{i}", p, "vote", s) for s in JUDGES for i, p in enumerate(packs(RAW, s))
        ]
    with ProcessPoolExecutor(int(workers)) as pool:
        futures = [pool.submit(judge if arms == "votes" else wrapper, j) for j in todo]
        for f in as_completed(futures):
            try:
                f.result()
            except Exception as err:
                print(str(err)[:100], flush=True)
                for t in futures:
                    t.cancel()
                raise
