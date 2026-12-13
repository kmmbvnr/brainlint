import json

from run458 import cases, shipped, standalone

from tests.test_reader_decider import FakeLunaClient, _preds


def test_belief_and_rule_scope(tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    client = FakeLunaClient(
        decisions_fn=lambda body: _preds({}, body),
        stage2_fn=lambda _: None,
        extract_fn=lambda _: dict(findings=[]),
    )
    for c in cases():
        path = tmp_path / c["case"]
        path.mkdir()
        shipped(client, c, path)
        first = json.loads(client.decisions_requests[-2]["input"])
        assert [m["belief"] for m in first["reader"]["active_misconceptions"]] == (
            [c["reader"]["belief"]] if c["reader"]["belief"] else []
        )
        assert first["earlier_prefix"] == []
        for a in ("luna-joint", "luna-MIS001", "luna-REF001"):
            assert standalone(client, c, a) == dict(findings=[])
        direct = client.extract_requests[-3:]
        assert len({r["input"][1]["content"] for r in direct}) == 1
        assert [
            len(
                r["text"]["format"]["schema"]["properties"]["findings"]["items"]["properties"][
                    "rule"
                ]["enum"]
            )
            for r in direct
        ] == [2, 1, 1]


def test_archived_calls(tmp_path, monkeypatch, capsys):
    import score458
    from archive458 import HERE, check, jobs, patch, restore
    from report458 import render

    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    requests, cost = check(folder)
    assert requests == 1319 and round(cost, 7) == 2.3009051
    for s in score458.SEEDS:
        p = f"votes-{s}.json"
        (tmp_path / p).write_bytes((HERE / p).read_bytes())
    monkeypatch.setattr(score458, "HERE", tmp_path)
    for p in HERE.glob("first-*.json"):
        (tmp_path / p.name).write_bytes(p.read_bytes())
    report = score458.summary()
    assert report["REF001|luna-joint|missing"]["useful"] == 18
    assert report["MIS001|astra-joint|all"]["harm"] == 6
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps(report))
    render(path)
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
    from trace458 import report as trace

    counts = trace(folder)
    assert counts["MIS001", True]["found"] == 18
    assert counts["MIS001", True]["would_add"] == 7
    assert not counts["MIS001", False]["would_add"]
    assert counts["REF001", True]["hit"] == 20
