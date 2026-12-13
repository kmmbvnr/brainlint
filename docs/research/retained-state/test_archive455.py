def test_archive(tmp_path):
    from archive455 import HERE, check, jobs, patch, restore

    folder = tmp_path / "raw"
    with patch("cuts_archive.jobs", jobs):
        restore(HERE / "observations.jsonl.gz", folder)
    calls, amount = check(folder)
    assert calls == 1478
    assert round(amount, 6) == 1.324994
    from gates455 import audit_gates

    probabilities, hits = audit_gates(folder)
    assert len(probabilities) == 64
    assert hits["2", "missing", "retained"] == 0
    assert probabilities["2", "missing", "retained"]["LOD003"] == 0.45
