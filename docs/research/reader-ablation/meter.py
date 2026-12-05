"""One shared, restart-safe reservation ledger for all stages of #265."""

import hashlib
import json
import sqlite3
import time
from pathlib import Path

import openai

CAPS = {"golden": 1.0, "d9": 2.75, "transfer": 0.35, "final": 0.40}
RATES = {"gpt-6-luna": (0.1, 0.01, 0.5), "gpt-6-astra": (10.0, 1.0, 50.0)}


class BudgetStop(Exception):
    pass


class Meter:
    def __init__(self, folder, stage):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.stage = stage
        self.db = self.folder / "requests.db"
        self.client = openai.OpenAI(max_retries=0, timeout=90)
        with sqlite3.connect(self.db) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS calls (
                digest TEXT PRIMARY KEY,stage TEXT,component TEXT,status TEXT,
                usd REAL,seconds REAL,input INTEGER,cached INTEGER,output INTEGER,
                response TEXT,error TEXT)""")

    def call(self, component, params):
        if params.get("store") is not False:
            raise ValueError("study requires store false")
        rate, discount, out_rate = RATES[params["model"]]
        raw = json.dumps(params, ensure_ascii=False, sort_keys=True).encode()
        digest = hashlib.sha256(raw).hexdigest()
        reserve = ((len(raw) + 1024) * rate + params["max_output_tokens"] * out_rate) / 1e6
        with sqlite3.connect(self.db, timeout=30) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status,response,error FROM calls WHERE digest=?", (digest,)
            ).fetchone()
            if not row:
                totals = dict(db.execute("SELECT stage,SUM(usd) FROM calls GROUP BY stage"))
                if (
                    sum(totals.values()) + reserve > 4.50
                    or totals.get(self.stage, 0) + reserve > CAPS[self.stage]
                ):
                    raise BudgetStop(self.stage)
                db.execute(
                    "INSERT INTO calls (digest,stage,component,status,usd) VALUES (?,?,?,?,?)",
                    (digest, self.stage, component, "pending", reserve),
                )
        if row:
            for _ in range(100):
                if row[0] != "pending":
                    break
                time.sleep(1)
                with sqlite3.connect(self.db) as db:
                    row = db.execute(
                        "SELECT status,response,error FROM calls WHERE digest=?", (digest,)
                    ).fetchone()
            if row[0] != "complete":
                raise ValueError(row[2] or row[0])
            from openai.types.responses import Response

            return Response.model_validate_json(row[1])
        start = time.monotonic()
        try:
            response = self.client.responses.create(**params)
            u = response.usage
            i, c, o = u.input_tokens, u.input_tokens_details.cached_tokens, u.output_tokens
            cost = ((i - c) * rate + c * discount + o * out_rate) / 1e6
            with sqlite3.connect(self.db, timeout=30) as db:
                db.execute(
                    "UPDATE calls SET status=?,usd=?,seconds=?,input=?,cached=?,output=?,response=?"
                    " WHERE digest=?",
                    (
                        "complete",
                        cost,
                        time.monotonic() - start,
                        i,
                        c,
                        o,
                        response.model_dump_json(),
                        digest,
                    ),
                )
            return response
        except Exception as exc:
            with sqlite3.connect(self.db, timeout=30) as db:
                db.execute(
                    "UPDATE calls SET status='error',error=?,seconds=? WHERE digest=?",
                    (type(exc).__name__, time.monotonic() - start, digest),
                )
            raise
