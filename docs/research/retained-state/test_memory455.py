from run455 import Capture, Ledger, cases, exposure, pipeline

from tests.test_reader_decider import FakeLunaClient, _preds


def test_exposure(tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    for c in cases():
        seen = []
        for arm in ("window", "retained"):
            folder = tmp_path / f"{c['case']}-{arm}"
            folder.mkdir()
            client = FakeLunaClient(
                decisions_fn=lambda body: _preds({}, body), stage2_fn=lambda _: None
            )
            meter = Capture(client, Ledger(tmp_path / "cost"), "test")
            pipeline(meter, c, arm, folder)
            assert len(meter.inputs) == 1
            seen.append(meter.inputs)
        exposure(c, *seen)
