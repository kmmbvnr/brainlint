import json

import pytest
from compare440 import ARMS, Audit, Ledger, cases, pipeline

from brainlint.sources import make_source
from brainlint.splitter import split_source
from tests.test_reader_decider import FakeLunaClient, _preds


def test_lines():
    for c in cases():
        _, sentences = split_source(make_source("text.txt", "\n".join(c["lines"]), "txt"))
        assert [s.text for s in sentences] == c["lines"]


@pytest.mark.parametrize("arm", ARMS[:5])
def test_visible(arm, tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "local"))
    c = next(cases())

    def response(req):
        s = json.loads(req["input"][1]["content"])["current_sentence"]
        return dict(
            rule="LOD002",
            quote=s,
            reason="missing premise",
            edit="please supply",
            taught_terms=[],
            addressed_misconceptions=[],
        )

    client = FakeLunaClient(
        decisions_fn=lambda body: _preds({q["name"]: 0.99 for q in body["questions"]}, body),
        stage2_fn=response,
    )
    create = client.create

    def with_usage(**request):
        res = create(**request)
        res.usage.model_dump = lambda: dict(input_tokens=300, output_tokens=60)
        return res

    client.create = with_usage
    meter = Audit(client, Ledger(tmp_path / "cost"), "test", c, arm)
    result = pipeline(meter, c, arm, tmp_path)
    assert len(meter.inputs) == 12
    assert result["incremental"] == [["LOD002"]] * 4
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    assert pipeline(None, c, arm, tmp_path, result["recording"]) == result


def test_archive_and_readings(tmp_path):
    from archive440 import HERE, check, jobs, patch, restore
    from score440 import count, first

    folder = tmp_path / "restored"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    calls, usd = check(folder)
    assert calls == 5730 and round(usd, 7) == 2.8185731
    assert count(first())["both"] == 55


def test_scope_of_credit():
    from score440 import SEEDS, measure, proposal, token

    c = next(cases())
    f = dict(line=3, rule="LOD002", reason="reason", edit="ask")
    other = dict(f, rule="LOD003", edit="guess")
    data = dict(calls=[], seconds=0, findings=[other, f, f])
    votes = {
        s: {
            token(s, proposal(c, f)): ["yes"] * 4 + ["no"],
            token(s, proposal(c, other)): ["no"] * 4 + ["yes"],
        }
        for s in SEEDS
    }
    r = measure(c, data, votes)
    assert r["useful"] == 1 and r["rank"] == 2 and r["prior_harm"] == 1
    assert r["harm"] == 1 and r["label_harm"] == 0
    votes[SEEDS[0]][token(SEEDS[0], proposal(c, f))][0] = "uncertain"
    r = measure(c, data, votes)
    assert r["pending"] == 2 and r["possible"] and not r["useful"]


def test_exposure(tmp_path, monkeypatch):
    import exposure440
    from archive440 import HERE, jobs, patch, restore
    from score440 import entries

    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", tmp_path / "raw")
    for seed in exposure440.SEEDS:
        original = json.loads((HERE / f"original-edits-{seed}.json").read_text())
        updates = json.loads((HERE / f"audit-{seed}.json").read_text())
        (tmp_path / f"edits-{seed}.json").write_text(json.dumps(original | updates))
    monkeypatch.setattr(exposure440, "HERE", tmp_path)
    monkeypatch.setitem(entries.__globals__, "HERE", tmp_path)
    results = exposure440.audit()
    assert results["LOD002", "identical"] == 22
    assert results["LOD003", "identical"] == 21
    assert results["LOD002", "positive", "cli", "harm"] == 11
