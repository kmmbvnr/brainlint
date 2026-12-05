"""Inventory frozen inputs and check demonstrations without reading held judgments."""

import argparse
import hashlib
import json
import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def phrases(text):
    words = re.findall(r"\w+", text.casefold())
    return {tuple(words[i : i + 8]) for i in range(len(words) - 7)}


def inventory(panel):
    examples = HERE / "examples.json"
    primary = json.loads(panel.read_text())
    files = sorted((ROOT / "tests/golden").glob("*.yaml"))
    sources = [f.with_suffix(".md") for f in files] + sorted((ROOT / "corpus/ai-docs").glob("*.md"))
    metadata = (
        files
        + sorted((ROOT / "corpus/ai-docs/annotations").glob("*.yaml"))
        + [ROOT / "corpus/ai-docs/personas.yaml"]
    )
    demo = set().union(*(phrases(v) for v in strings(json.loads(examples.read_text())["examples"])))
    hits = []
    for p in [*sources, *metadata, panel]:
        vals = strings(json.loads(p.read_text())) if p == panel else [p.read_text()]
        if any(phrases(v) & demo for v in vals):
            hits.append(p.name)
    annotations = [yaml.safe_load(f.read_text()) for f in files]
    return {
        "baseline": "efb0d312ed812c3d4fdbe6c6bb283eb7b1459c7b",
        "example_sha256": digest(examples),
        "fresh_sha256": digest(panel),
        "fresh_passages": len(primary),
        "fresh_readings": sum(len(v["profiles"]) for v in primary.values()),
        "golden_cases": len(files),
        "golden_positions": sum(len(d["sentences"]) for d in annotations),
        "golden_judgments": sum(len(row["expect"]) for d in annotations for row in d["sentences"]),
        "shared_eight_word_sequences_in": hits,
        "file_sha256": {str(p.relative_to(ROOT)): digest(p) for p in sorted(sources + metadata)},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", type=Path)
    result = inventory(parser.parse_args().panel)
    print(json.dumps(result, indent=2))
    if result["shared_eight_word_sequences_in"]:
        raise SystemExit(1)
