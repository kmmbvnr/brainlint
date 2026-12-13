"""Explicitly metered research runs. Use separate credentials for Claude and judges."""

import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from long422 import (
    HERE,
    MODEL,
    RAW,
    SEEDS,
    encode,
    load,
    packets,
    params,
    parse,
    request,
    tasks,
    validate,
    verify,
)

sys.path.insert(0, str(HERE.parent / "combined-study"))
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
# isort: split
from host470 import session
from meter import Ledger

lock = threading.Lock()


def trial(t):
    k, a, i = t
    name = f"{k}-{a}-{i}"
    p = RAW / (name + ".json")
    if p.exists():
        return
    ledger = Ledger(RAW / "sonnet.db", 11_000_000)
    row = ledger.reserve(name, MODEL, 210000)
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        d = session(tmp, MODEL, "plain", request(k, a), 0.21)
    d["seconds"] = time.monotonic() - start
    p.write_text(encode(d))
    ledger.settle(row, d["usd"] * 1e6)
    assert not d["error"] and list(d["model"]) == [MODEL]
    print(name, len(parse(d["output"])), round(d["usd"], 5), flush=True)


def judge(t):
    import openai

    s, i, p = t
    data = params(p, s)
    ledger = Ledger(RAW / "judge.db", 20_000_000)
    rate = 10 if s == 428 else 0.1
    bound = (len(encode(data).encode()) + 4096) * 1.25 * rate + 3800 * rate * 5
    for j in range(3):
        name = f"vote-{s}-{i}-{j}"
        path = RAW / (name + ".json")
        if not path.exists():
            row = ledger.reserve(name, SEEDS[s], int(bound) + 1)
            with openai.OpenAI(max_retries=0, timeout=180) as sdk:
                res = sdk.responses.create(**data)
            usage = res.usage.model_dump()
            cost = rate * (
                usage["input_tokens"]
                + usage["output_tokens"] * 5
                + 0.25 * (usage["input_tokens_details"].get("cache_write_tokens") or 0)
            )
            assert cost <= bound
            path.write_text(
                encode(dict(model=res.model, raw=res.output_text, usage=usage, usd=cost / 1e6))
            )
            ledger.settle(row, cost)
            print(name, round(cost / 1e6, 6), flush=True)
        try:
            validate(p, load(path)["raw"])
            return
        except (AssertionError, KeyError, ValueError):
            pass
    raise ValueError(name)


if __name__ == "__main__":
    verify()
    assert sys.argv[1:] in (["--read"], ["--judge"])
    reading = sys.argv[1] == "--read"
    todo = tasks() if reading else [(s, i, p) for s in SEEDS for i, p in enumerate(packets(RAW, s))]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(trial if reading else judge, todo))
