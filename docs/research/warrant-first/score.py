"""Unmask independent judgments and tabulate the eight matched evidence changes."""

import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
data = json.loads(gzip.decompress((ROOT / "evidence.json.gz").read_bytes()))
masked = json.loads((ROOT / "qa-scores.json").read_text())
key = json.loads((ROOT / "qa-key.json").read_text())
for arm in ("cli", "warrant", "controlled"):
    scores = {}
    for reading, row in masked.items():
        label = next((k for k, v in data["assignment"][reading].items() if v == arm), "controlled")
        scores[reading] = row[label]
    print(arm)
    for group in ("all", "explain", "qualify_or_check", "none", "novice", "expert", "en", "ru"):
        subset = [
            v
            for k, v in scores.items()
            if group
            in (
                "all",
                v["expected_action"],
                k.split("-")[1],
                data["provenance"]["cases"][k.split("-")[0]]["lang"],
            )
        ]
        print(
            group,
            len(subset),
            {
                k: sum(v[k] for v in subset)
                for k in (
                    "exact",
                    "target_correct",
                    "later_correct",
                    "harmful_rationalization",
                    "false_impossibility",
                )
            },
            "false edits",
            sum(len(v["false_edit_lines"]) for v in subset),
        )
    flips = []
    for family in sorted({c["family"] for c in data["provenance"]["cases"].values()}):
        members = [k for k, v in data["provenance"]["cases"].items() if v["family"] == family]
        implicit = next(k for k in members if key[k + "-novice"]["action"] == "explain")
        unsupported = next(k for k in members if key[k + "-novice"]["action"] == "qualify_or_check")
        for reader in ("novice", "expert"):
            pair = [scores[k + "-" + reader] for k in (implicit, unsupported)]
            if all(v["exact"] for v in pair):
                flips.append((family, reader))
    print("exact paired flips", flips)
