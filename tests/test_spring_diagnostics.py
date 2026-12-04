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


def test_nonadjacent_indicator_observation_in_both_languages(tmp_path, capsys):
    # Independent CC0 paper-indicator passages by QA for issue #242.
    path = Path(__file__).parent / "fixtures" / "spring" / "transfer.json"
    for case in json.loads(path.read_text()).values():
        profile = tmp_path / "readers.yaml"
        profile.write_text(json.dumps(case["profile"]))
        article = tmp_path / "article.txt"
        rows = case["extractions"]
        article.write_text("\n".join(r["text"] for r in rows))
        fixture = tmp_path / "record.json"
        fixture.write_text(json.dumps({"extractions": rows}))
        args = [
            "check",
            str(article),
            "--config",
            str(profile),
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--format",
            "json",
        ]
        assert main(args) == 1
        diagnostics = json.loads(capsys.readouterr().out)["diagnostics"]
        assert [(d["rule_id"], d["line"], d["metrics"]["personas"]) for d in diagnostics] == [
            ("LOD003", 3, ["novice"]),
            ("LOD002", 5, ["novice"]),
        ]
        assert (
            rows[-1]["extraction"]["prerequisites"][0]["proposition"].rstrip(".")
            in diagnostics[-1]["message"]
        )
