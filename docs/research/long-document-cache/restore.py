"""Restore the two public historical response sets into a new empty study cache."""

import gzip
import json
import sys
from pathlib import Path

from brainlint.llm import ResponseCache

if __name__ == "__main__":
    bundle, destination = map(Path, sys.argv[1:])
    destination.mkdir(exist_ok=False)
    cache = ResponseCache(destination)
    with gzip.open(Path(__file__).with_name("results.json.gz")) as stream:
        docs = json.load(stream)
    for name, doc in docs.items():
        recording = json.loads((bundle / "records" / (name + ".json")).read_bytes())
        for entry, sentence in zip(doc["index"], recording["extractions"], strict=True):
            cache.put(
                entry["key"],
                {
                    "usage": entry["usage"],
                    "raw": sentence["raw"],
                    "prompt_version": entry["version"],
                    "model": recording["recorded_with"]["model"],
                },
            )
