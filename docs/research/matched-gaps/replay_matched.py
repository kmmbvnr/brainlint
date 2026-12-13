"""Cross-check the raw matrix and reconstruct every CLI verdict without an API key."""

import json
import math
import os
import tempfile
from pathlib import Path

from actions import jobs
from meter import LIMIT, RATES
from panel import HERE
from run import production, verify


def check_cost(arm, calls):
    if not calls:
        raise ValueError("Missing usage")
    total = 0
    for row in calls:
        model = row["model"]
        if model != ("gpt-6-luna" if arm == "cli" else arm):
            raise ValueError("Unexpected arm model")
        i, o = RATES[model]
        cost = ((row["input"] + row["written"] * 0.25) * i + row["output"] * o) / 1e6
        if cost <= 0 or not math.isclose(cost, row["upper_usd"]):
            raise ValueError("Cost mismatch")
        total += cost
    return total


def replay(folder):
    for manifest in ("first.sha256", "run.sha256", "scoring.sha256"):
        verify(manifest)
    expected = {name for name, *_ in jobs()}
    found = {p.stem for p in folder.glob("*.json")}
    if found != expected:
        raise ValueError(f"Missing {len(expected - found)}, unexpected {len(found - expected)}")
    total = 0
    replayed = 0
    errors = []
    for name, c, arm, _k in jobs():
        row = json.loads((folder / f"{name}.json").read_text())
        if row.get("error"):
            errors.append(name)
            continue
        total += check_cost(arm, row["calls"])
        if arm == "cli":
            with tempfile.TemporaryDirectory() as d:
                restored = production(None, c, Path(d), row["recording"])
            for field in ("trace", "findings"):
                if row[field] != restored[field]:
                    raise ValueError(f"Replay mismatch in {name} {field}")
            replayed += 1
    if errors:
        raise ValueError(f"{len(errors)} invalid responses, first {errors[0]}")
    if total > LIMIT / 1e6:
        raise ValueError("Cost exceeds cap")
    return dict(jobs=len(found), cli_replayed=replayed, upper_usd=total)


if __name__ == "__main__":
    os.environ["BRAINLINT_OFFLINE"] = "1"
    os.environ.pop("OPENAI_API_KEY", None)
    print(json.dumps(replay(HERE / "raw")))
