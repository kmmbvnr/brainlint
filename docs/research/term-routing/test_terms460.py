from run460 import admit, cases, shipped

from tests.test_reader_decider import FakeLunaClient, _preds


def test_masks(tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    for c in cases():
        path = tmp_path / c["case"]
        path.mkdir()
        client = FakeLunaClient(
            decisions_fn=lambda body: _preds({"LOD003": 0.60}, body), stage2_fn=lambda _: None
        )
        row = shipped(client, c, path)
        assert not row["selected"] and admit(row["screens"], 0.5) == [1, 2, 3]
    assert admit([{"LOD002": 0.51, "LOD003": 0.31}], 0.70) == [1]
