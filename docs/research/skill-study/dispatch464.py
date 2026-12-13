"""Dispatch the frozen Luna ballot loop concurrently, one independent batch per worker."""

import json
import time
from concurrent.futures import ThreadPoolExecutor

import openai
from host464 import CAP, RAW, Ledger, encode, verify
from judge464 import SEEDS, judge, packs, valid


def run(i, payload, ledger):
    seed = SEEDS[0]
    with openai.OpenAI(max_retries=0, timeout=120) as client:
        for attempt in range(3):
            name = f"vote-{seed}-{i}-{attempt}"
            path = RAW / f"{name}.json"
            if not path.exists():
                start = time.monotonic()
                result = judge(client, name, payload, seed, ledger)
                result.update(seconds=time.monotonic() - start)
                path.write_text(encode(result))
                print(name, ledger.total(), flush=True)
            try:
                valid(json.loads(path.read_text())["raw"], payload)
                break
            except (ValueError, KeyError, AssertionError, TypeError):
                continue
        else:
            raise ValueError(name)


if __name__ == "__main__":
    import sys

    assert sys.argv[1:] == ["--live"]
    verify()
    ledger = Ledger(RAW / "cost.sqlite", CAP)
    with ThreadPoolExecutor(8) as pool:
        tasks = [pool.submit(run, i, v, ledger) for i, v in enumerate(packs(RAW, SEEDS[0]))]
        for t in tasks:
            t.result()
