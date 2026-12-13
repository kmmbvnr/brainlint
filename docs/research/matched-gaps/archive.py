"""Round-trip the expected outputs only. Never include caches or the live ledger."""

import argparse
import gzip
import json
import re
import tempfile
from pathlib import Path

from actions import jobs
from panel import HERE, encode

ARCHIVE = HERE / "observations.jsonl.gz"
PRIVATE = re.compile(r"sk-[a-zA-Z0-9_-]{20,}|/Users/|/private/|OPENAI_API_KEY|Bearer ")


def records_for_release(folder):
    for name, *_ in jobs():
        row = json.loads((folder / f"{name}.json").read_text())
        line = encode([name, row])
        if PRIVATE.search(line):
            raise ValueError(f"Inspect private field in {name}")
        yield (line + "\n").encode()


def extract(archive, folder):
    with gzip.open(archive, "rt") as stream:
        for line, (expected, *_) in zip(stream, jobs(), strict=True):
            name, row = json.loads(line)
            if name != expected:
                raise ValueError(f"Unexpected record for {expected}")
            with (folder / f"{expected}.json").open("x") as out:
                out.write(encode(row))


def publish(folder, archive):
    with (
        archive.open("xb") as out,
        gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as stream,
    ):
        stream.writelines(records_for_release(folder))
    with tempfile.TemporaryDirectory() as d:
        extract(archive, Path(d))
        for name, *_ in jobs():
            path = f"{name}.json"
            if (Path(d) / path).read_bytes() != (folder / path).read_bytes():
                raise ValueError(f"Roundtrip mismatch in {name}")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--pack", action="store_true")
    if args.parse_args().pack:
        publish(HERE / "raw", ARCHIVE)
    else:
        (HERE / "raw").mkdir()
        extract(ARCHIVE, HERE / "raw")
