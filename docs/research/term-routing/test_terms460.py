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


def test_study_reproduction(tmp_path, monkeypatch, capsys):
    import json
    import shutil

    import report460
    import score460
    from archive460 import HERE, check, jobs, patch, restore

    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    calls, usd = check(folder)
    assert calls == 903 and abs(usd - 1.0355891) < 1e-7
    for pattern in ("first-*.json", "votes-*.json"):
        for f in HERE.glob(pattern):
            shutil.copy(f, tmp_path)
    for module in (report460, score460):
        monkeypatch.setattr(module, "HERE", tmp_path)
    metrics = score460.summary()
    (folder / "metrics.json").write_text(json.dumps(metrics))
    report460.render()
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
