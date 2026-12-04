from __future__ import annotations

import json

import pytest

from brainlint.cli import EXIT_ERROR, EXIT_FINDINGS, EXIT_OK, main

CASES = [
    ("en/event-loop.md", "en/personas.yaml", "en"),
    ("ru/hash-table.md", "ru/personas.yaml", "ru"),
]


@pytest.mark.parametrize(("article", "personas", "language"), CASES)
def test_json_prints_sentences_with_spans(examples, capsys, article, personas, language) -> None:
    code = main(
        [
            "check",
            str(examples / article),
            "--personas",
            str(examples / personas),
            "--format",
            "json",
        ]
    )
    assert code == EXIT_OK
    report = json.loads(capsys.readouterr().out)
    assert report["language"] == language
    assert report["findings"] == []
    source = (examples / article).read_text(encoding="utf-8")
    assert len(report["sentences"]) == 10
    for sentence in report["sentences"]:
        start, end = sentence["span"]
        assert " ".join(source[start:end].split()) == sentence["text"]
        assert set(sentence) == {"id", "text", "span", "section", "extraction"}


def test_text_format_with_replay(examples, capsys) -> None:
    code = main(
        [
            "check",
            str(examples / "en/event-loop.md"),
            "--personas",
            str(examples / "en/personas.yaml"),
            "--replay",
            str(examples / "en/event-loop.replay.json"),
        ]
    )
    out = capsys.readouterr().out
    assert code == EXIT_FINDINGS
    assert "## The queue" in out
    assert "  s4 9:1  When an asynchronous operation finishes" in out
    assert "! novice: missing_bridge" in out
    assert out.rstrip().endswith("2 findings")


def test_json_with_replay_lists_findings(examples, capsys) -> None:
    code = main(
        [
            "check",
            str(examples / "ru/hash-table.md"),
            "--personas",
            str(examples / "ru/personas.yaml"),
            "--replay",
            str(examples / "ru/hash-table.replay.json"),
            "--format",
            "json",
        ]
    )
    report = json.loads(capsys.readouterr().out)
    assert code == EXIT_FINDINGS
    assert report["findings"][0] == {
        "sentence_id": "s10",
        "span": report["sentences"][9]["span"],
        "persona_id": "novice",
        "code": "missing_bridge",
        "message": "«Разрешение коллизий» в тексте не объяснялось.",
        "severity": "warning",
    }
    assert report["sentences"][3]["extraction"]["introduced"] == [
        {"id": "bucket", "surface": "номер корзины"}
    ]


def test_errors_exit_with_2(examples, tmp_path, capsys) -> None:
    missing = tmp_path / "nope.md"
    code = main(["check", str(missing), "--personas", str(examples / "en/personas.yaml")])
    assert code == EXIT_ERROR
    assert "brainlint: error:" in capsys.readouterr().err

    article = tmp_path / "a.md"
    article.write_text("Unrecorded sentence.", encoding="utf-8")
    code = main(
        [
            "check",
            str(article),
            "--personas",
            str(examples / "en/personas.yaml"),
            "--replay",
            str(examples / "en/event-loop.replay.json"),
        ]
    )
    assert code == EXIT_ERROR
    assert "no recorded extraction for s1" in capsys.readouterr().err


def test_lang_override(examples, capsys) -> None:
    main(
        [
            "check",
            str(examples / "en/event-loop.md"),
            "--personas",
            str(examples / "en/personas.yaml"),
            "--lang",
            "ru",
            "--format",
            "json",
        ]
    )
    assert json.loads(capsys.readouterr().out)["language"] == "ru"
