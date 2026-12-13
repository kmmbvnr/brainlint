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
