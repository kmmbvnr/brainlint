"""Reconstruct all jobs and validate the inputs of the five pipeline variants."""

import json
import os
import sys
import tempfile
from pathlib import Path

from compare440 import CAP, HERE, check_input, jobs, pipeline, verify
from replay_matched import check_cost

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from unittest.mock import patch

from cuts_archive import restore, write


def check(folder, replay=False):
    verify()
    total = requests = 0
    for name, c, arm, _ in jobs():
        row = json.loads((folder / f"{name}.json").read_text())
        direct = arm.startswith("gpt")
        total += check_cost(arm if direct else "cli", row["calls"])
        requests += len(row["calls"])
        if direct:
            assert not row["inputs"] and len(row["calls"]) == 1
            continue
        assert len(row["inputs"]) == len(row["calls"])
        screens = []
        for p in row["inputs"]:
            check_input(p, c, arm)
            if "earlier_prefix" in p and "enabled_rules" not in p:
                screens.append(p["current_sentence"])
        assert screens == c["lines"]
        if replay:
            with (
                tempfile.TemporaryDirectory() as tmp,
                patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
            ):
                data = pipeline(None, c, arm, Path(tmp), row["recording"])
            for key in ("findings", "trace", "incremental"):
                if data[key] != row[key]:
                    raise ValueError((name, key))
    assert total <= CAP / 1e6
    return requests, total


if __name__ == "__main__":
    folder = HERE / "raw"
    archive = HERE / "observations.jsonl.gz"
    if sys.argv[1:] == ["--pack"]:
        print(check(folder))
        with patch("cuts_archive.jobs", jobs):
            write(folder, archive)
    else:
        if not folder.exists():
            with patch("cuts_archive.jobs", jobs):
                restore(archive, folder)
        print(check(folder, True))
