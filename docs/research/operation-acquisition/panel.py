"""Run frozen QA inputs or the previously recorded #226 corpus through all arms."""

import argparse
import json
import tempfile
from pathlib import Path

from replay import evaluate


def run(folder):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    results = {}
    for case in manifest.values():
        for cfg in case["configs"]:
            flags = [
                "check",
                str(folder / case["source"]),
                "--fixtures",
                str(folder / case["record"]),
                "--backend",
                "replay",
                "--config",
                str(folder / cfg),
                "--format",
                "json",
                "--explain",
                "--reader-summary",
            ]
            result = {arm: evaluate(flags, arm) for arm in ("shipped", "remove", "bound")}
            for arm in result.values():
                for w in arm["diagnostics"]:
                    w.pop("path", None)
            results[Path(cfg).stem] = result
    return results


def historical(folder):
    data = Path("docs/research/example-ablation")
    cases = json.loads((data / "inputs.json").read_bytes())
    records = json.loads((data / "recordings.json").read_bytes())
    manifest = {}
    for name, case in cases.items():
        source = name + ".txt"
        record = name + ".json"
        (folder / source).write_text(case["text"])
        (folder / record).write_text(json.dumps({"extractions": records[name]}))
        target = next(iter(case["concepts"]))  # Original #226 profile builder.
        personas = [
            {
                "id": reader,
                "stereotype": prior,
                "overlay": {target: 0 if reader == "novice" else 2},
                "goal": case["goal"],
                "audience": "primary" if reader == "novice" else "secondary",
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
            for reader, prior in case["priors"].items()
        ]
        config = name + ".yaml"
        (folder / config).write_text(
            json.dumps(
                {
                    "lang": case["lang"],
                    "concepts": {k: {"label": v} for k, v in case["concepts"].items()},
                    "personas": personas,
                }
            )
        )
        manifest[name] = {"source": source, "record": record, "configs": [config]}
    (folder / "manifest.json").write_text(json.dumps(manifest))
    return run(folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--panel", type=Path, help="Local QA panel; omission selects historical replays")
    options = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        data = run(options.panel) if options.panel else historical(Path(tmp))
    options.output.write_text(json.dumps(data, ensure_ascii=False, indent=2))
