import pytest
from analyze441 import features, fit
from predict441 import READER, shipped

from tests.test_reader_decider import FakeLunaClient, _preds


def test_adjustment():
    assert fit([([1, x], 3 + 4 * x) for x in range(8)]) == pytest.approx([3, 4])
    assert features(
        dict(sentence_text="A detailed account", variant="orig", sentence_index="1"), 2
    )[2:] == pytest.approx([0.5, 16 / 3, 1 / 3, 0])


def test_reader(tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "local"))
    client = FakeLunaClient(decisions_fn=lambda body: _preds({}, body), stage2_fn=lambda _: None)
    assert shipped(
        client, dict(reader=READER, lines=["A sentence.", "A second one."]), tmp_path
    ) == dict(findings=[])
    assert len(client.decisions_requests) == 2


def test_published_usage():
    import json

    from predict441 import ARMS, HERE, PAIRS, verify
    from replay_matched import check_cost

    verify()
    data = [json.loads(s) for s in (HERE / "flags.jsonl").read_text().splitlines()]
    assert len(data) == 180
    assert {(r["doc"], r["arm"], r["k"]) for r in data} == {
        (f"text_{p:02d}{suffix}", arm, k)
        for p in PAIRS
        for suffix in ("", "_simp")
        for arm in ARMS
        for k in range(3)
    }
    assert sum(check_cost(r["arm"], r["calls"]) for r in data) == pytest.approx(2.331002)
    assert all(set(r) == {"doc", "arm", "k", "error", "flags", "calls", "seconds"} for r in data)
    assert sum(bool(r["error"]) for r in data) == 3


def test_refit_and_peer_exclusion(monkeypatch):
    import sensitivity441

    rows = [(p, f"{p}-{w}", [1], [p], p + w) for p in range(1, 6) for w in range(3)]
    flags = {p: p for p in range(1, 6)}
    assert sensitivity441.slopes(rows, flags, 0)[0] == 1
    monkeypatch.setattr(sensitivity441, "run", lambda data, other: other)
    peers = sensitivity441.peer(rows)
    assert peers[1, "1-0"] == 2.5
    assert peers[1, "1-2"] == 1.5
