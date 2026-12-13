import json

import pytest
from meter import Ledger, Meter
from panel import ballots, readings
from run import direct, production, verify

from brainlint.sources import make_source
from brainlint.splitter import split_source
from tests.test_reader_decider import FakeLunaClient, _preds


def test_freeze():
    verify("first.sha256")
    cases = list(readings())
    assert len(cases) == 384
    assert len({c["topic"] for c in cases if c["primary"]}) == 16
    assert sum(c["primary"] for c in cases) == 16
    assert all(c["gap"] for c in cases if c["primary"])
    assert [len(p) for p in ballots(cases, 724)] == [32, 96, 192]
    for c in cases:
        _, sentences = split_source(make_source("text.txt", "\n".join(c["lines"]), "txt"))
        assert [s.text for s in sentences] == c["lines"]


def test_ledger(tmp_path):
    path = tmp_path / "usage"
    a = Ledger(path, 100)
    b = Ledger(path, 100)
    key = a.reserve("x", "test", 75)
    with pytest.raises(RuntimeError):
        b.reserve("y", "test", 26)
    a.settle(key, 20)
    b.settle(b.reserve("y", "test", 80))
    assert a.total() == 0.0001
    with pytest.raises(RuntimeError):
        a.reserve("x", "test", 0)


def test_cli(tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "local"))
    client = FakeLunaClient(decisions_fn=lambda body: _preds({}, body), stage2_fn=lambda _: None)
    meter = Meter(client, Ledger(tmp_path / "ledger"), "offline")
    c = next(readings())
    result = production(meter, c, tmp_path)
    assert len(meter.calls) == len(c["lines"])
    assert json.loads(client.decisions_requests[0]["input"])["reader"]["explicit_known"] == [
        c["reader"]["prior"]
    ]
    assert result["findings"] == []
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    replay = production(None, c, tmp_path, result["recording"])
    assert result == replay


def test_bad_output():
    client = FakeLunaClient(
        decisions_fn=None,
        stage2_fn=None,
        extract_fn=lambda _: {"findings": [{"line": 0, "rule": "OTHER"}]},
    )
    assert "error" in direct(client, "test", next(readings()))


def test_first_readings():
    from prefix import first_readings, summarize

    summary = summarize()
    assert summary["all"]["n"] == 320
    assert summary["all"]["both"] == 308
    assert summary["initial"]["both"] == 30
    assert summary["all"]["agree"] == 318
    disputed = {c["topic"] for c, t, a, b in first_readings() if (t != a or t != b)}
    assert disputed == {"03", "04"}
