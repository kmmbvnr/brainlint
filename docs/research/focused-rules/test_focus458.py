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
