"""Reserve before sending. Shared across workers and restarts. No retry on transport errors."""

import sqlite3
from pathlib import Path

from panel import encode

# USD per million tokens from #359, including full input pricing on cache hits.
RATES = {"gpt-6-astra": (10, 50), "gpt-6-luna": (0.1, 0.5)}
LIMIT = 20_000_000  # microdollars


class Ledger:
    def __init__(self, path: Path, limit=LIMIT):
        self.path = path
        self.limit = limit
        with self.connect() as db:
            db.execute(
                "create table if not exists calls(job text, model text, held integer, "
                "cost real, status text)"
            )

    def connect(self):
        return sqlite3.connect(self.path, timeout=30)

    def reserve(self, job, model, amount):
        with self.connect() as db:
            db.execute("begin immediate")
            spent, failed = db.execute(
                "select coalesce(sum(coalesce(cost,held)),0), "
                "count(case when status='failed' then 1 end) from calls"
            ).fetchone()
            if failed or spent + amount > self.limit:
                raise RuntimeError("Budget or failed-call stop")
            return db.execute(
                "insert into calls values(?,?,?,NULL,'open')", (job, model, amount)
            ).lastrowid

    def settle(self, row, cost=None):
        with self.connect() as db:
            db.execute(
                "update calls set cost=?, status=? where rowid=? and status='open'",
                (cost, "ok" if cost is not None else "failed", row),
            )

    def total(self):
        with self.connect() as db:
            return (
                db.execute("select coalesce(sum(coalesce(cost,held)),0) from calls").fetchone()[0]
                / 1e6
            )


class Meter:
    def __init__(self, client, ledger, job):
        self.client = client
        self.ledger = ledger
        self.job = job
        self.responses = self
        self.calls = []

    def call(self, params, request, decisions):
        model = params["model"]
        inp, out = RATES[model]
        # All inputs are short UTF-8 text with schema, no tools or media.
        # Reserve full body bytes plus 4096 tokens of framing, ignore cache discounts.
        if len(encode(params).encode()) > 48000:
            raise ValueError("unexpected request size")
        bound = (len(encode(params).encode()) + 4096) * inp * 1.25
        if not decisions:
            bound += params["max_output_tokens"] * out
        row = self.ledger.reserve(self.job, model, int(bound) + 1)
        try:
            response = request()
            usage = response["usage"] if decisions else response.usage.model_dump()
            details = usage.get("input_tokens_details") or {}
            tokens = usage["input_tokens"]
            generated = usage.get("output_tokens", 0) if decisions else usage["output_tokens"]
            written = details.get("cache_write_tokens", 0)
            cost = (tokens + written * 0.25) * inp + generated * out
            if not 0 < cost <= bound:
                raise ValueError("Unexpected usage")
            self.calls.append(
                dict(
                    model=model,
                    decisions=decisions,
                    input=tokens,
                    output=generated,
                    written=written,
                    cached=details.get("cached_tokens", 0),
                    upper_usd=cost / 1e6,
                )
            )
        except BaseException as exc:
            self.ledger.settle(row)
            self.calls.append(
                dict(error=type(exc).__name__, status=getattr(exc, "status_code", None))
            )
            raise
        self.ledger.settle(row, cost)
        return response

    def post(self, path, **kwargs):
        if path != "/decisions":
            raise ValueError(path)
        return self.call(kwargs["body"], lambda: self.client.post(path, **kwargs), True)

    def create(self, **kwargs):
        return self.call(kwargs, lambda: self.client.responses.create(**kwargs), False)
