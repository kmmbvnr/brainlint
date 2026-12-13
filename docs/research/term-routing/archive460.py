"""Verify treatment exposure, usage and CLI replay."""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from run460 import CAP, HERE, jobs, shipped, verify

# isort: split
from replay_matched import check_cost

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from cuts_archive import restore, write


def check(folder, replay=False):
    verify()
    amount = calls = 0
    for name, c, a, _ in jobs():
        r = json.loads((folder / f"{name}.json").read_text())
        amount += check_cost(a, r["calls"])
        calls += len(r["calls"])
        if replay and a == "cli":
            with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, BRAINLINT_OFFLINE="1"):
                data = shipped(None, c, Path(d), r["recording"])
            for key in ("findings", "screens", "selected", "trace"):
                assert r[key] == data[key]
    assert amount <= CAP / 1e6
    return calls, amount


if __name__ == "__main__":
    folder = HERE / "raw"
    archive = HERE / "observations.jsonl.gz"
    with patch("cuts_archive.jobs", jobs):
        if sys.argv[1:] == ["--pack"]:
            print(check(folder))
            write(folder, archive)
        else:
            if not folder.exists():
                restore(archive, folder)
            print(check(folder, True))
