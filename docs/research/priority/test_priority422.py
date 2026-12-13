"""Offline checks only."""

from math import isclose, log2

from priority422 import DOCS, HERE, candidates, parse, reference, request, score
from replaypriority import report


def test_discounts():
    key = {1: 1, 2: 3, 3: 2}
    assert score(key, [2, 3, 1]) == (1, 0)
    assert score({}, []) == (0, 0)
    assert score(key, [0, 1, 1]) == (1 / log2(3) / (7 + 3 / log2(3) + 0.5), 1)
    assert score(key, [0, 0, 0, 2]) == (0, 1)
    best, chance = reference({1: 2}, [1, 0])
    assert best == 1
    assert isclose(chance, (1 + 1 / log2(3)) / 2)
    assert reference(key, []) == (0, 0)
    assert reference({1: 1}, [1, 1, 1]) == (1, 1)


def test_shared_pool():
    pool = candidates("en1", 1, [[1, "a", "b"], [2, "c", "d"]])
    assert (
        request("en1", "C", pool).split("Choose from the supplied")[1]
        == request("en1", "D", pool).split("Choose from the supplied")[1]
    )
    d = dict(output="[2,0,true,1]", denied=0, turns=1, error=False)
    assert parse("en1", "C", d, pool) == [pool[1]["item"], None, None]
    assert parse("en1", "D", dict(d, output="broken"), pool) == []


def test_replay():
    assert len(DOCS) == 12
    for k in DOCS:
        s = (HERE / "sources" / k / "guide.txt").read_text()
        assert len(s.split()) >= 1000 and sum(bool(x.strip()) for x in s.splitlines()) >= 100
    table, log = report()
    assert (HERE / "tables.md").read_text() == table
    assert (HERE / "results.json").read_text() == log
