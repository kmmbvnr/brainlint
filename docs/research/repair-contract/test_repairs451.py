from archive451 import HERE, check, jobs, patch, restore
from repair451 import prompt
from score451 import count, first, grade


def test_exposure(tmp_path):
    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", lambda: jobs(folder)):
        restore(HERE / "observations.jsonl.gz", folder)
    n, calls, total = check(folder)
    assert (n, calls, round(total, 7)) == (580, 1054, 0.9605795)
    assert count(first())["both"] == 46
    for _, c, _, _, extra in jobs(folder):
        if not extra:
            continue
        _, source, f = extra
        a, b = [prompt(c, f, source, arm) for arm in ("write", "ask")]
        assert a["input"].pop(0) != b["input"].pop(0)
        assert a == b
        assert f["edit"] not in a["input"][0]["content"] or f["edit"] in f["reason"]


def test_grade():
    a = ["yes"] * 4 + ["no", "span", "why", "no", "no"]
    assert grade(a, a)["good"]
    b = [*a[:7], "yes", "no"]
    assert not grade(a, b)["good"] and grade(a, b)["pending"]
    assert grade(b, b)["invention"]


def test_tables(tmp_path, capsys):
    import json

    from report451 import render
    from score451 import SEEDS, score

    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", lambda: jobs(folder)):
        restore(HERE / "observations.jsonl.gz", folder)
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    data = score(folder, votes)
    assert data["LOD002|ask|0|both|gap"]["credit"] == 21
    assert data["LOD003|ask|0|both|gap"]["harm"] == 1
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps(data))
    render(path)
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
    from practical451 import practical

    rows = practical(folder)
    assert rows[0][3:6] == [25.0, 16.7, 37.5]
    assert rows[6][3:6] == [33.3, 8.3, 58.3]
