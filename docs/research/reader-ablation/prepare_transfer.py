"""Convert QA inputs into ordinary CLI configs, keeping labels out of the model context."""

import argparse
import hashlib
import json
from pathlib import Path

from brainlint.config import load_config

DIGEST = "5cc9855cee55a98e2c3d9f4c39fe31cc3a882218731a069bebde63d8dcb27ee0"


def prepare(manifest, dest):
    assert hashlib.sha256(manifest.read_bytes()).hexdigest() == DIGEST
    dest.mkdir(parents=True, exist_ok=True)
    cases = json.loads(manifest.read_text())
    prepared = {}
    for stem, case in cases.items():
        source = dest / (stem + ".txt")
        source.write_text(case["text"] + "\n")
        for p in case["profiles"]:
            category, goal = p["id"].rsplit("-", 1)
            overlay = case["explicit_overlays"][category]
            profile = {
                "id": "reader",
                "stereotype": " ".join(dict.fromkeys((p["stereotype"], p["description"]))),
                "goal": p["goal"],
                "overlay": overlay,
                "audience": "primary",
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
            config = {"lang": case["lang"], "concepts": case["concepts"], "personas": [profile]}
            loaded = load_config(overrides=config)
            assert dict(loaded.personas.primary.overlay) == overlay
            key = f"{stem}-{category}-{goal}"
            path = dest / (key + ".yaml")
            path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
            prepared[key] = {"source": source.name, "config": path.name}
    assert len(prepared) == 48
    (dest / "readings.json").write_text(json.dumps(prepared, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    prepare(args.manifest, args.destination)
