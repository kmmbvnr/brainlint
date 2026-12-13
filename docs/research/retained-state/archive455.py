"""Verify treatment exposure, usage and CLI replay."""

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from run455 import CAP, HERE, audit, exposure, jobs, pipeline, verify

# isort: split
from replay_matched import check_cost

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from cuts_archive import restore, write


def check(folder, replay=False):
    verify()
    amount = calls = 0
    window = {}
    for name, c, a, k in jobs():
        r = json.loads((folder / f"{name}.json").read_text())
        assert len(r["inputs"]) == len(r["calls"])
        audit(c, a, r["inputs"])
        if a == "window":
            window[c["case"], k] = r["inputs"]
        if a == "retained":
            exposure(c, window[c["case"], k], r["inputs"])
        amount += check_cost(a if a.startswith("gpt") else "cli", r["calls"])
        calls += len(r["calls"])
        if replay and not a.startswith("gpt"):
            with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, BRAINLINT_OFFLINE="1"):
                data = pipeline(None, c, a, Path(d), r["recording"])
            for key in ("findings", "trace", "incremental"):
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
