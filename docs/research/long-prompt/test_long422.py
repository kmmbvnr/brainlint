"""Replay every assigned input and check publication tables without model calls."""

from long422 import DOCS, HERE, PROFILES, READERS, load, marks, span
from recovery422 import intact, readings
from replaylong import audit, unpack
from reportlong import display


def test_offsets_and_ambiguity():
    text = "Начало\nкот кот\n🐾 кот\n"
    assert span(text, dict(line=2, quote="кот")) is None
    assert span(text, dict(line=1, quote="🐾")) is None
    assert span(text, dict(line=3, quote="кот")) == [17, 20]
    assert text[slice(*span(text, dict(line=3, quote="🐾")))] == "🐾"
    assert span(text, dict(line=0, quote="кот")) is None


def test_malformed_output():
    ok, items = intact('[{"line":1,"quote":"a","reason":"why","action":"ask"},{"line":2}]')
    assert not ok and len(items) == 1


def test_panel():
    assert len(PROFILES) == 8 and sum(len(marks(k)) for k in PROFILES) == 21
    for k in PROFILES:
        assert marks(k)
        for seed in READERS:
            start, end = load(HERE / f"first{seed}.json")[k]["clean"]
            assert sum(bool(s.strip()) for s in DOCS[k].splitlines()[start - 1 : end]) >= 5


def test_results(tmp_path, capsys):
    folder = tmp_path / "raw"
    unpack(folder)
    votes, links, _, totals = audit(folder)
    assert all(len(v) == 210 for v in votes.values())
    assert sum(totals.values()) < 35
    assert len(links) == 210 and sum(bool(x) for x in links.values()) == 51
    assigned = list(readings(folder))
    assert len(assigned) == 48 and sum(t[3] for t in assigned) == 45
    display(folder, votes, links)
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
