"""The inference process reads only the sentence inventory and project code."""

import contextlib
import csv
import hashlib
import io
import json
import os
import random
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from unittest.mock import patch

from brainlint import cli, llm
from brainlint.sources import make_source
from brainlint.splitter import split_source

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "matched-gaps"))
from meter import Ledger, Meter  # noqa: E402
from run import direct, encode  # noqa: E402

PAIRS = (1, 11, 13, 16, 19, 20, 28, 33, 38, 39)
ARMS = ("cli", "gpt-6-luna", "gpt-6-astra")
CAP = 9_000_000
READER = dict(
    stereotype="Adult general reader without medical training",
    goal="Understand the main point of this passage and how it follows from the evidence.",
    prior="Research articles can report observations.",
)


def verify(manifest="lock.sha256", only=None):
    for line in (HERE / manifest).read_text().splitlines():
        h, p = line.split()
        if only and only != p:
            continue
        if hashlib.sha256((HERE / p).read_bytes()).hexdigest() != h:
            raise ValueError(p)


def inventory():
    verify("data.sha256", "raw/sentences.csv")
    docs = defaultdict(list)
    with (HERE / "raw/sentences.csv").open() as f:
        for r in csv.DictReader(f):
            if int(r["doc_pair_id"]) in PAIRS:
                docs[r["doc_id"]].append(r)
    assert len(docs) == 20
    for rows in docs.values():
        assert [int(r["sentence_index"]) for r in rows] == list(range(1, len(rows) + 1))
        text = "\n".join(r["sentence_text"] for r in rows)
        _, ss = split_source(make_source("text.txt", text, "txt"))
        assert all(text.count("\n", 0, s.span[0]) == text.count("\n", 0, s.span[1]) for s in ss)
        assert {text.count("\n", 0, s.span[0]) for s in ss} == set(range(len(rows)))
    return docs


def jobs():
    for doc, rows in inventory().items():
        c = dict(reader=READER, lines=[r["sentence_text"] for r in rows])
        for arm in ARMS:
            for k in range(3):
                yield f"{doc}-{arm}-{k}", doc, c, arm, k


def shipped(client, c, folder):
    path = folder / "text.txt"
    cfg = folder / "config.yaml"
    path.write_text("\n".join(c["lines"]) + "\n")
    cfg.write_text(
        encode(
            dict(
                lang="en",
                concepts=dict(background=READER["prior"]),
                personas=[
                    dict(
                        id="target",
                        audience="primary",
                        stereotype=READER["stereotype"],
                        goal=READER["goal"],
                        overlay=dict(background=3),
                        load_ceiling=3,
                        informativeness_floor=0,
                    )
                ],
            )
        )
    )
    os.environ["BRAINLINT_CACHE"] = str(folder / "cache")
    with (
        patch.object(llm, "make_openai_client", lambda *_a, **_kw: client),
        contextlib.redirect_stdout(io.StringIO()) as out,
    ):
        rc = cli.main(
            ["check", str(path), "--config", str(cfg), "--format", "json", "--decider", "luna"]
        )
    if rc not in (0, 1):
        raise ValueError("CLI failed")
    return dict(
        findings=[
            dict(line=f["line"], rule=f["rule_id"])
            for f in json.loads(out.getvalue())["diagnostics"]
        ]
    )


def worker(job):
    import openai

    name, doc, c, arm, k = job
    ledger = Ledger(HERE / "raw/cost.sqlite", CAP)
    with openai.OpenAI(max_retries=0, timeout=90) as sdk, tempfile.TemporaryDirectory() as tmp:
        client = Meter(sdk, ledger, name)
        start = time.monotonic()
        data = shipped(client, c, Path(tmp)) if arm == "cli" else direct(client, arm, c)
        flags = sorted({(f["line"], f["rule"]) for f in data.get("findings", [])})
        assert all(1 <= line <= len(c["lines"]) for line, _ in flags)
        row = dict(
            doc=doc,
            arm=arm,
            k=k,
            error=data.get("error"),
            flags=flags,
            calls=client.calls,
            seconds=time.monotonic() - start,
        )
        with (HERE / "raw" / f"{name}.json").open("x") as out:
            out.write(encode(row))
        return name, row["error"], ledger.total()


if __name__ == "__main__":
    verify()
    work = list(jobs())
    assert len(work) == 180
    if sys.argv[1:] == ["--live"]:
        assert __debug__
        ledger = Ledger(HERE / "raw/cost.sqlite", CAP)
        random.Random(441).shuffle(work)
        with ProcessPoolExecutor(12) as pool:
            items = [
                pool.submit(worker, j) for j in work if not (HERE / "raw" / f"{j[0]}.json").exists()
            ]
            for i, future in enumerate(as_completed(items), 1):
                print(i, *future.result(), flush=True)
