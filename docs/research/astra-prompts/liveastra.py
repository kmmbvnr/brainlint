"""Explicit live collection only. Shared accounting with separate caps."""

import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from astra422 import HERE, PROFILES, RAW, cli_case, encode, jobs, verify
from cli422a import production

sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from meter import Ledger, Meter


def review(task):
    import openai

    name, q, n = task
    p = RAW / (name + ".json")
    if p.exists():
        return
    db = Ledger(RAW / "astra.db", 18_000_000)
    params = dict(
        model="gpt-6-astra", input=q, store=False, max_output_tokens=n, reasoning=dict(effort="low")
    )
    bound = int((len(encode(params).encode()) + 4096) * 12.5 + 50 * n) + 1
    row = db.reserve(name, params["model"], bound)
    with openai.OpenAI(max_retries=0, timeout=260) as client:
        r = client.responses.create(**params)
    u = r.usage.model_dump()
    amount = 10 * (
        u["input_tokens"]
        + 5 * u["output_tokens"]
        + 0.25 * (u["input_tokens_details"].get("cache_write_tokens") or 0)
    )
    p.write_text(
        encode(
            dict(
                params=params,
                model=r.model,
                status=r.status,
                usage=u,
                output=r.output_text,
                usd=amount / 1e6,
            )
        )
    )
    db.settle(row, amount)
    assert 0 < amount <= bound
    print(name, r.status, round(db.total(), 4), flush=True)


def cli(k):
    import openai

    p = RAW / (k + "-L.json")
    if p.exists():
        return
    db = Ledger(RAW / "cli.db", 5_000_000)
    with openai.OpenAI(max_retries=0, timeout=160) as sdk, tempfile.TemporaryDirectory() as tmp:
        client = Meter(sdk, db, k)
        result = production(client, cli_case(k), Path(tmp))
        result["calls"] = client.calls
        p.write_text(encode(result))
    print(k, len(client.calls), db.total(), flush=True)


if __name__ == "__main__":
    verify()
    RAW.mkdir(exist_ok=True)
    if sys.argv[1:] == ["--cli"]:
        with ProcessPoolExecutor(6) as pool:
            list(pool.map(cli, PROFILES))
    elif sys.argv[1:] == ["--astra"]:
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(review, jobs()))
    else:
        raise SystemExit("Requires --cli or --astra")
