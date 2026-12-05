"""Replay independent input files and write arm-labelled local results."""

import argparse
import json
from pathlib import Path

from replay import replay


def evaluate(folder):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    results = {}
    for case in manifest.values():
        for cfg in case["configs"]:
            args = [
                "check",
                str(folder / case["source"]),
                "--config",
                str(folder / cfg),
                "--fixtures",
                str(folder / case["record"]),
                "--backend",
                "replay",
                "--format",
                "json",
                "--explain",
                "--reader-summary",
            ]
            pair = {arm: replay(args, arm == "hold") for arm in ("ship", "hold")}
            assert pair["ship"]["source"] == pair["hold"]["source"]
            assert (
                pair["ship"]["steps"][0]["raw_candidates"]
                == pair["hold"]["steps"][0]["raw_candidates"]
            )
            for run in pair.values():
                for warning in run["report"]["diagnostics"]:
                    warning.pop("path", None)
            results[Path(cfg).stem] = pair
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(evaluate(args.inputs), ensure_ascii=False, indent=2))
