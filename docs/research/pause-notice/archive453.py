"""Reconstruct each CLI report and validate prices in job order."""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from run453 import CAP, HERE, jobs, production, verify

# isort: split
from replay_matched import check_cost

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from cuts_archive import restore, write


def check(folder, replay=False):
    verify()
    total = requests = 0
    for name, c, a, _ in jobs():
        row = json.loads((folder / f"{name}.json").read_text())
        total += check_cost(a, row["calls"])
        requests += len(row["calls"])
        if a == "cli" and replay:
            with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, BRAINLINT_OFFLINE="1"):
                data = production(None, c, Path(d), row["recording"])
            with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, BRAINLINT_OFFLINE="1"):
                base = production(None, c, Path(d), row["recording"], False)
            assert base["notes"] == [] and row["notes"] == data["notes"]
            assert row["trace"] == data["trace"] == base["trace"]
            assert row["baseline"] == data["baseline"] == base["baseline"]
    assert total <= CAP / 1e6
    return requests, total


if __name__ == "__main__":
    path = HERE / "observations.jsonl.gz"
    folder = HERE / "raw"
    with patch("cuts_archive.jobs", jobs):
        if sys.argv[1:] == ["--pack"]:
            print(check(folder))
            write(folder, path)
        else:
            if not folder.exists():
                restore(path, folder)
            print(check(folder, True))
