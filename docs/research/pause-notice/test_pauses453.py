import json

from archive453 import HERE, jobs, patch, restore
from report453 import render
from reproduce453 import prepare
from score453 import first


def test_reproduce(tmp_path, capsys):
    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    assert len(first()) == 112
    import hashlib

    prototype = prepare(tmp_path / "snapshot")
    for line in (HERE / "run.sha256").read_text().splitlines():
        key, path = line.split()
        assert hashlib.sha256((prototype / path).read_bytes()).hexdigest() == key
    render(folder)
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()


def test_hypothetical_moves(tmp_path):
    from score453 import SEEDS, encode, packet

    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    judgments = {}
    for s in SEEDS:
        objects = packet(folder, s)
        votes = json.loads((HERE / f"moves-{s}.json").read_text())
        assert set(objects) == set(votes)
        for token, obj in objects.items():
            result, order, reason = votes[token]
            seq = list(range(1, len(obj["sentences"]) + 1))
            seq.insert(obj["line"] - 1, seq.pop(obj["later"] - 1))
            assert order == seq and reason.strip()
            judgments.setdefault(encode(obj), []).append(result)
    assert sum(v == ["better", "better"] for v in judgments.values()) == 6
    assert sum(v == ["worse", "worse"] for v in judgments.values()) == 1
