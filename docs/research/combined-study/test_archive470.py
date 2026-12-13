"""All tests offline, including regeneration of the exact tables."""

import json

from audit470 import audit, unpack
from detail470 import details, keys
from host470 import HERE
from report470 import render
from study470 import CASES, jobs, marks


def test_frozen_inputs():
    assert len(CASES) == 16 and len(jobs()) == 192
    for k, c in CASES.items():
        assert (
            c["lines"] == (HERE / "sources" / c["topic"] / "excerpt.txt").read_text().splitlines()
        )
        for seed in (117, 829):
            ballot = json.loads((HERE / f"first{seed}.json").read_text())[k]
            assert all(
                1 <= i <= len(c["lines"]) and reason and (j == 0 or i < j <= len(c["lines"]))
                for i, reason, j in ballot
            )
    assert len(keys()) == sum(len(marks(k)) for k in CASES) == 17


def test_study_results(tmp_path, capsys):
    folder = tmp_path / "review"
    unpack(folder)
    votes, links, _, _ = audit(folder)
    for gen, file in [(render, "tables.md"), (details, "details.md")]:
        gen(folder, votes, links)
        assert capsys.readouterr().out == (HERE / file).read_text()
