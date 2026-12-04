"""Ordinary CLI replay of the original Russian paraphrase supplied for #242."""

import json
from pathlib import Path

from brainlint.cli import main


def test_missing_inference_and_first_definition_are_distinct(capsys):
    data = Path(__file__).parent / "fixtures" / "spring"
    args = [
        "check",
        str(data / "spring.txt"),
        "--config",
        str(data / "readers.yaml"),
        "--backend",
        "replay",
        "--fixtures",
        str(data / "record.json"),
        "--format",
        "json",
    ]
    assert main(args) == 1
    result = json.loads(capsys.readouterr().out)
    assert [(d["line"], d["rule_id"], d["metrics"]["personas"]) for d in result["diagnostics"]] == [
        (3, "LOD003", ["novice"]),
        (5, "LOD002", ["novice"]),
    ]
    message = result["diagnostics"][-1]["message"]
    assert "Нагрев пружины свидетельствует об увеличении её внутренней энергии" in message
    novice, graduate = result["texts"][0]["summary"]["reader_outcomes"]
    assert any(e["kind"] == "gap" and e["line"] == 5 for e in novice["history"])
    assert any(e["kind"] == "connection" and e["line"] == 5 for e in graduate["history"])
