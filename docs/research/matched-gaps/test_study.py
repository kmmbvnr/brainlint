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


def test_cost_and_missing_data():
    from score_matched import aggregate

    c = next(readings())
    failed = dict(error="malformed", calls=[dict(upper_usd=0.01)], seconds=1)
    r = aggregate([c], {c["case"]: failed}, None)
    assert r["counts"]["cost_upper_usd"] == 0.01
    assert r["summary"]["invalid"] == 1
    assert r["summary"]["abstentions"] == 0
    assert aggregate([c], {}, None)["summary"]["missing"] == 1
    silent = dict(findings=[], calls=[], seconds=1)
    r = aggregate([c], {c["case"]: silent}, None)
    assert r["summary"]["useful_recall"]["value"] == 0
    assert r["summary"]["helpful_share"]["value"] is None


def test_masked_scoring():
    from actions import SEEDS, proposal
    from panel import digest, encode
    from score_matched import aggregate

    c = next(readings())
    a = dict(line=c["focus"], rule=c["rule"], reason="missing premise", edit="invent one")
    b = {**a, "edit": "request the local rule"}
    run = {c["case"]: dict(findings=[a, b, b], seconds=1, calls=[])}
    votes = {
        s: {
            digest(str(s) + encode(proposal(c, f)))[:16]: v
            for f, v in ((a, ["yes", "yes", "no", "no", "yes"]), (b, ["yes"] * 4 + ["no"]))
        }
        for s in SEEDS
    }
    r = aggregate([c], run, votes)
    assert r["first_ranks"] == [2] and r["counts"]["prior_harm"] == 1
    assert r["summary"]["helpful_share"]["value"] == 1 / 3
    assert r["summary"]["useful_recall"]["value"] == 1
    assert aggregate([c], run, None)["summary"]["useful_recall"] is None
    votes[SEEDS[0]][digest(str(SEEDS[0]) + encode(proposal(c, b)))[:16]][0] = "no"
    assert aggregate([c], run, votes)["summary"]["unjudged"] == 2


def test_sign_check():
    from score_matched import paired

    assert paired({"ru": [1, 1, 0, 0], "en": [1, 1, 0, 0]})["sign_p"] == 0.125
    assert paired({"ru": [1, 1, 1, 1], "en": [1, 1, 1, 0]})["sign_p"] == 0.015625
    assert paired({"ru": [1, 1, 1, 1], "en": [1, 1]}) is None


def test_complete_matrix(tmp_path):
    from actions import jobs, pack
    from score_matched import report

    silent = json.dumps(dict(findings=[], calls=[], seconds=1))
    for name, _c, _arm, _k in jobs():
        (tmp_path / f"{name}.json").write_text(silent)
    assert not pack(tmp_path, 724)
    data = report(tmp_path)
    for rule in ("LOD002", "LOD003"):
        r = data[rule]["cli"]
        assert r["stability"]["value"] is None
        assert r["variation"]["primary"]["useful_recall"]["mean"] == 0
        assert len(r["groups"]) == 3
        assert all(
            len(g) == 8 and all(v["verdict"] == "fail" for v in g.values()) for g in r["groups"]
        )
        assert r["primary"][0]["summary"]["all_marks"] == 8
        assert data[rule]["paired"]["gpt-6-astra"]["ties"] == 8
