"""Mechanism checks with supplied evidence. No independent editorial judgments."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from replay import trace


def probe(folder, name, rows, concepts):
    config = folder / "config.yaml"
    config.write_text(
        yaml.safe_dump(
            {
                "lang": "en",
                "concepts": concepts,
                "personas": [
                    {
                        "id": "target",
                        "stereotype": "reader",
                        "load_ceiling": 3,
                        "informativeness_floor": 0,
                    }
                ],
            }
        )
    )
    text = folder / (name + ".txt")
    text.write_text("\n\n".join(s for s, _ in rows))
    fixture = folder / "record.json"
    fixture.write_text(json.dumps({"extractions": [{"text": s, "extraction": e} for s, e in rows]}))
    return trace(text, fixture, config)


def run(folder):
    results = {}
    first = "The panel is ready for storage."
    premises = [
        {"concept": "dry", "proposition": "The surface has dried.", "stated_in_text": False},
        {"concept": "seal", "proposition": "The seal has set.", "stated_in_text": False},
    ]
    for name, ordered in [("dry-first", premises), ("seal-first", list(reversed(premises)))]:
        results[name] = probe(
            folder,
            name,
            [(first, {"role": "claim", "prerequisites": ordered})],
            {"dry": "dry", "seal": "seal"},
        )
    for name, obj in [("reference-repaired", "shim"), ("reference-unrelated", "pad")]:
        rows = [
            ("Insert this shim.", {"used": [{"concept": "shim", "surface": "this shim"}]}),
            ("Open the lid.", {"role": "instruction"}),
            (f"The thin spacer is a {obj}.", {"introduced": [{"concept": obj, "surface": obj}]}),
        ]
        results[name] = probe(folder, name, rows, {"shim": "shim", "pad": "pad"})
    return results


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        Path(sys.argv[1]).write_text(
            json.dumps(run(Path(tmp)), ensure_ascii=False, sort_keys=True) + "\n"
        )
