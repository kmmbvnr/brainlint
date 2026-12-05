"""Known recorded controls and separately labeled counterfactual supplied sequences."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from belief_trace import reading


def historical(folder, bundle):
    results = {}
    sample = Path("qa/samples/readme-event-loop")
    for label, source in [
        ("original", Path("examples/en/event-loop.md")),
        ("edited", sample / "edited.md"),
    ]:
        results[label] = reading(
            source, sample / (label + "-record.json"), Path("examples/en/brainlint.yaml")
        )
    for name in ["en-06-misconception", "ru-05-misconception"]:
        base = Path("tests/golden")
        case = yaml.safe_load((base / (name + ".yaml")).read_bytes())
        cfg = folder / "golden.yaml"
        cfg.write_text(
            yaml.safe_dump(
                {
                    "lang": case["language"],
                    "concepts": case["concepts"],
                    "personas": case["personas"],
                }
            )
        )
        results[name] = reading(
            base / case["text"], Path("tests/fixtures/golden") / (name + ".json"), cfg
        )
    for doc in json.loads((bundle / "manifest.json").read_bytes()):
        name = doc["id"]
        results[name] = reading(
            Path("corpus/ai-docs") / (name + ".md"),
            bundle / "records" / (name + ".json"),
            bundle / "configs" / (name + ".yaml"),
            doc["language"],
        )
    return results


def probes(folder, inputs):
    results = {}

    def load(name):
        return json.loads((inputs / (name + ".json")).read_bytes())["extractions"]

    for mechanism, affirmation, wrong in [("T8", "G6", "C4"), ("W3", "S2", "E7")]:
        established = load(mechanism)
        reasserted = [established[0], load(affirmation)[0], *established[1:]]
        misplaced = load(wrong)
        misplaced[0]["extraction"]["misconceptions"] = established[0]["extraction"][
            "misconceptions"
        ]
        for label, rows in [("reasserted", reasserted), ("wrong-owner-injection", misplaced)]:
            source = folder / "case.txt"
            source.write_text("\n\n".join(r["text"] for r in rows))
            record = folder / "record.json"
            record.write_text(json.dumps({"extractions": rows}, ensure_ascii=False))
            results[mechanism + "-" + label] = reading(
                source, record, inputs / (mechanism + "-prior.yaml")
            )
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["historical", "probes"])
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    with TemporaryDirectory() as tmp:
        fn = historical if args.mode == "historical" else probes
        values = fn(Path(tmp), args.folder)
    args.output.write_text(json.dumps(values, ensure_ascii=False, sort_keys=True) + "\n")
