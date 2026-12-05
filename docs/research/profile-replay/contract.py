"""Exercise exact cache lookup, canonical binding and stale recording transfer offline."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from historical import run

from brainlint.llm import ResponseCache


def controls(cases, folder):
    cache = ResponseCache(folder / "cache")
    os.environ["BRAINLINT_CACHE"] = str(folder / "cache")
    os.environ["BRAINLINT_OFFLINE"] = "1"
    os.environ["BRAINLINT_OFFLINE_VERSION"] = "extract-v4"
    os.environ.pop("OPENAI_API_KEY", None)
    results = {}
    for name, case in cases.items():
        source = folder / "case.txt"
        source.write_text(case["text"])
        config = folder / "reader.yaml"
        config.write_text(
            yaml.safe_dump(
                {
                    "lang": case["lang"],
                    "concepts": case["concepts"],
                    "personas": [
                        {
                            "id": "target",
                            "stereotype": "Reader",
                            "overlay": case["overlay"],
                            "load_ceiling": 3,
                            "informativeness_floor": 0,
                        }
                    ],
                }
            )
        )
        record = folder / (name + ".json")
        args = (source, config, record, case["lang"], 1, 1)
        initial = run(*args, "openai")
        key = initial["requests"][0]["key"]
        if not initial["hits"]:
            cache.put(key, {"raw": case["observation"]})
        else:
            assert cache.get(key)["raw"] == case["observation"]
        bound = run(*args, "openai")
        assert bound["hits"] == 1 and bound["status"] < 2
        results[name] = dict(initial_hits=initial["hits"], key=key, matched=bound)
        # Transfer the already-canonical single-sentence fixture only when the
        # article text is identical to one observed with an empty vocabulary.
        for prior in cases.values():
            if prior["concepts"] or case["text"] != prior["text"] or not case["concepts"]:
                continue
            record.write_text(
                json.dumps(
                    {"extractions": [{"text": case["text"], "extraction": prior["observation"]}]}
                )
            )
            results[name]["stale"] = run(*args, "replay")
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        results = controls(json.loads(args.inputs.read_bytes()), Path(tmp))
    args.output.write_text(json.dumps(results, ensure_ascii=False, sort_keys=True) + "\n")
