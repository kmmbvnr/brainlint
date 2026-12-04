import json

from brainlint import cli


def test_grouped_message_preserves_each_readers_evidence(capsys, examples):
    path = examples / "en"
    assert (
        cli.main(
            [
                "check",
                str(path / "event-loop.md"),
                "--config",
                str(path / "brainlint.yaml"),
                "--fixtures",
                str(path / "fixtures/event-loop.json"),
                "--format",
                "json",
            ]
        )
        == 1
    )
    diagnostics = json.loads(capsys.readouterr().out)["diagnostics"]
    findings = {d["metrics"]["sentence"]: d for d in diagnostics if d["rule_id"] == "LOD003"}
    fourth = findings["s4"]
    assert fourth["metrics"]["personas"] == ["novice", "target", "expert"]
    assert {p: items[0]["quote"] for p, items in fourth["metrics"]["evidence"].items()} == {
        "novice": "callback",
        "target": "a `fetch()` call",
        "expert": "a `fetch()` call",
    }
    assert "For novice readers, “callback”" in fourth["message"]
    assert "For target and expert readers, “a `fetch()` call”" in fourth["message"]
    assert fourth["message"].count("a `fetch()` call") == 1
    shared = findings["s7"]["message"]
    assert "For target and expert readers, “timer callback”" in shared
    assert shared.count("timer callback") == 1
