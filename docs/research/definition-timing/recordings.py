"""Inventory timing proposals on the existing recorded D9 and golden texts."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from compare import run


def measure(d9, folder):
    results = {}
    for doc in json.loads((d9 / "manifest.json").read_bytes()):
        name = doc["id"]
        results[name] = run(
            Path("corpus/ai-docs") / (name + ".md"),
            d9 / "configs" / (name + ".yaml"),
            d9 / "records" / (name + ".json"),
        )
    for path in sorted(Path("tests/golden").glob("*.yaml")):
        case = yaml.safe_load(path.read_bytes())
        cfg = folder / "config.yaml"
        cfg.write_text(
            yaml.safe_dump(
                {
                    "lang": case["language"],
                    "personas": case["personas"],
                    "concepts": case.get("concepts") or {},
                }
            )
        )
        results[path.stem] = run(
            path.parent / case["text"], cfg, Path("tests/fixtures/golden") / (path.stem + ".json")
        )
    return results


if __name__ == "__main__":
    os.environ["BRAINLINT_OFFLINE"] = "1"
    with TemporaryDirectory() as tmp:
        result = measure(Path(sys.argv[1]), Path(tmp))
    Path(sys.argv[2]).write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
