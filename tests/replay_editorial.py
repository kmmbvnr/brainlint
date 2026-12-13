"""Compare archived detection proxies with offline editorial scores. No model calls."""

import json
import runpy
from pathlib import Path

from tests.editorial_score import Mark, score

ROOT = Path(__file__).resolve().parents[1] / "docs/research"


def replay(study):
    first = study == 359
    folder = ROOT / ("luna-k3-validation" if first else "red001-argument-free")
    legacy = runpy.run_path(str(folder / ("run_k3.py" if first else "run_eval.py")))
    raw = json.loads((folder / "panel-key.json").read_bytes())
    key = {}
    for case, entry in raw.items():
        line = entry["expected_line"] if first else entry["line"]
        key[case] = (
            [Mark(line, entry["expected_rule"] if first else entry["expect"])] if line else []
        )
    archive = folder / ("k3-results.json" if first else "sealed-results.json")
    for arm, runs in json.loads(archive.read_bytes())["runs"].items():
        for index, run in enumerate(runs if isinstance(runs, list) else [runs], 1):
            panel = {case: run[case] for case in key if case in run}
            if first:
                old = legacy["score_run"](panel, raw)["precision"]
            elif arm.startswith("standalone"):
                old = legacy["score_standalone"](panel, raw)["helpful_share"]
            else:
                old = legacy["score_cli_pass"](panel, raw, {})["helpful_share"]
            yield {
                "study": study,
                "arm": arm,
                "pass": index,
                "legacy_precision" if first else "legacy_helpful_share": old,
                "unrecoverable_findings": sum(
                    max(0, r.get("count", 1) - 1) for r in panel.values()
                ),
                **score(key, panel),
            }


if __name__ == "__main__":
    print(json.dumps([*replay(359), *replay(425)], indent=2, allow_nan=False))
