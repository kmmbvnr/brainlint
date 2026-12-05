"""Trace the shared conclusion after all-position predictions are frozen."""

import argparse
import gzip
import json
import tempfile
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import read_source


def trace(data):
    rows = {}
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        for key, reading in data["readings"].items():
            stem = key.split("-")[0]
            text = data["sources"][stem]
            target = len(text.splitlines())
            source = folder / f"{stem}.txt"
            source.write_text(text)
            config = folder / f"{key}.yaml"
            config.write_text(reading["config"])
            fixture = ReplayFixture.model_validate(reading["record"])
            result = lint(
                read_source(str(source)), load_config(str(config)), ReplayExtractor(fixture)
            )
            step = result.analysis.steps[-1]
            raw = fixture.extractions[-1]
            assert raw.text == text.splitlines()[-1]
            rows[key] = {
                "target_line": target,
                "extracted_prerequisites": len(raw.extraction.prerequisites),
                "complete_triplets": sum(
                    bool(p.target and p.given and p.proposition)
                    for p in raw.extraction.prerequisites
                ),
                "retained_prerequisites": len(step.extraction.prerequisites),
                "ranked": [s.rule_id for s in step.personas[0].decision.candidates],
                "displayed": [
                    d["rule_id"] for d in reading["cli"]["diagnostics"] if d["line"] == target
                ],
                "triplet_action": reading["triplets"][str(target)]
                .get("response", {})
                .get("action"),
                "prefix_action": reading["warrant"][str(target)].get("response", {}).get("action"),
            }
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    print(json.dumps(trace(json.loads(gzip.decompress(args.archive.read_bytes()))), indent=2))
