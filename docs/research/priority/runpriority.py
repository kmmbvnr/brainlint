"""Explicit live collection. No paid calls in replay."""

import os
import random
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from priority422 import (
    DOCS,
    HERE,
    MODELS,
    RAW,
    READERS,
    SONNET,
    TASKS,
    ballots,
    candidates,
    encode,
    load,
    masked,
    parse,
    request,
    validate,
    verify,
)

sys.path.insert(0, str(HERE.parent / "combined-study"))
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
# isort: split
from host470 import session
from meter import Ledger


def call(name, model, q):
    p = RAW / (name + ".json")
    if p.exists():
        d = load(p)
        assert d["input"] == q
        return d
    ledger = Ledger(RAW / "cost.db", 15_000_000)
    if model == MODELS[932]:
        import openai

        bound = int((len(q.encode()) + 5000) * 0.125 + 4096 * 0.5) + 1
        row = ledger.reserve(name, model, bound)
        with openai.OpenAI(max_retries=0, timeout=180) as client:
            r = client.responses.create(
                model=model,
                store=False,
                reasoning=dict(effort="low"),
                max_output_tokens=4096,
                input=q,
            )
        usage = r.usage.model_dump()
        cost = 0.1 * (
            usage["input_tokens"]
            + 5 * usage["output_tokens"]
            + 0.25 * (usage["input_tokens_details"].get("cache_write_tokens") or 0)
        )
        d = dict(input=q, output=r.output_text, usage=usage, model={r.model: {}}, usd=cost / 1e6)
    else:
        assert not os.getenv("OPENAI_API_KEY")
        bound = 210000 if model == SONNET else 100000
        row = ledger.reserve(name, model, bound)
        with tempfile.TemporaryDirectory() as tmp:
            d = session(tmp, model, "plain", q, bound / 1e6)
    p.write_text(encode(d))
    ledger.settle(row, d["usd"] * 1e6)
    print(name, round(d["usd"], 5), flush=True)
    assert 0 < d["usd"] * 1e6 <= bound
    return d


def trial(t):
    k, i, a = t
    pool = None
    if a in "CD":
        pool = candidates(k, i, trial((k, i, "P")))
    d = call(f"{k}-{i}-{a}", SONNET, request(k, a, pool))
    return parse(k, a, d, pool)


def vote(t):
    s, name, items, q = t
    for j in range(3):
        d = call(f"vote-{s}-{name}-{j}", MODELS[s], q)
        try:
            validate(items, d["output"])
            return
        except (TypeError, ValueError, AssertionError, KeyError, AttributeError):
            pass
    raise ValueError(name)


def main(mode):
    verify()
    RAW.mkdir(exist_ok=True)
    with ThreadPoolExecutor(10) as workers:
        if mode in ("--collect", "--rank"):
            tasks = [(k, i, a) for k, i in TASKS for a in ("ABP" if mode == "--collect" else "CD")]
            random.Random(422).shuffle(tasks)
            list(workers.map(trial, tasks))
        else:
            rows = {
                (k, i, a): parse(k, a, load(RAW / f"{k}-{i}-{a}.json"))
                for k, i in TASKS
                for a in "ABP"
            }
            if mode == "--mask":
                for r in READERS:
                    for k in DOCS:
                        (RAW / f"{r}-{k}.json").write_text(encode(masked(rows, r, k)))
            else:
                s = {"--haiku": 715, "--luna": 932}[mode]
                list(workers.map(vote, [(s, *t) for t in ballots(rows, s)]))


if __name__ == "__main__":
    main(sys.argv[1])
