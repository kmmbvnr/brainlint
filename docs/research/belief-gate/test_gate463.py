import json
from unittest.mock import patch

from archive463 import HERE, check, jobs, restore
from gate463 import SEEDS, ballots, cases
from report463 import render
from score463 import classify, encode, grade, rows


def test_prefix():
    for seed in SEEDS:
        for i, pack in enumerate(ballots(list(cases()), seed)):
            first = json.loads((HERE / f"first-{seed}-{i}.json").read_text())
            assert set(first) == set(pack)
            assert all(v[0] == (2 if i == 0 else 0) and v[1].strip() for v in first.values())


def test_rubric():
    yes = ["yes"] * 4 + ["no"]
    harm = [*yes[:4], "yes"]
    assert classify(yes, yes) == "good"
    assert classify(yes, harm) == "pending"
    assert classify(harm, harm) == "harm"


def test_paired_reports(tmp_path, capsys):
    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    n, cost = check(folder)
    assert n == 551 and round(cost, 7) == 0.0699231
    data = list(rows(folder))
    assert len(data) == 120
    grade(data, HERE)
    render(json.loads(encode(data)))
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
