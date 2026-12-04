import io
import json
import sys
from pathlib import Path

import pytest
import yaml

import brainlint
from brainlint import cli


def test_no_config_check_and_noninteractive_stdin(tmp_path, monkeypatch, capsys, examples):
    monkeypatch.chdir(tmp_path)
    article = examples / "en/event-loop.md"
    fixture = str(examples / "en/fixtures/event-loop.json")
    for path in (str(article), "-"):
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(article.read_bytes())))
        assert (
            cli.main(
                [
                    "check",
                    path,
                    "--stdin-format",
                    "md",
                    "--backend",
                    "replay",
                    "--fixtures",
                    fixture,
                    "--format",
                    "json",
                ]
            )
            == 1
        )
        result = json.loads(capsys.readouterr().out)
        assert set(result["texts"][0]["summary"]["personas"]["counts"]) == {"target"}
        assert result["diagnostics"]
    assert not Path("brainlint.yaml").exists()
    config = brainlint.load_config(overrides={"llm": {"backend": "replay", "fixtures": fixture}})
    analysis = brainlint.analyze_text(article.read_text(), kind="markdown", config=config)
    assert analysis.personas.ids == ["target"]
    assert analysis.steps


def test_init_defaults_and_existing_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n" * 4))
    assert cli.main(["init"]) == 0
    path = Path("brainlint.yaml")
    assert brainlint.load_config(str(path)).personas == brainlint.load_config().personas
    before = path.read_bytes()
    assert cli.main(["init"]) == 2
    assert "already exists" in capsys.readouterr().err
    assert path.read_bytes() == before


@pytest.mark.parametrize("exception", [KeyboardInterrupt, EOFError])
def test_cancel_init(tmp_path, monkeypatch, exception):
    monkeypatch.chdir(tmp_path)
    answers = iter(["ru", "Редактор"])

    def ask(prompt):
        try:
            return next(answers)
        except StopIteration:
            raise exception from None

    monkeypatch.setattr("builtins.input", ask)
    assert cli.main(["init"]) == 2
    assert not list(tmp_path.iterdir())


def test_russian_reader_discovery_mastery_and_precedence(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys, "stdin", io.StringIO("ru\nПрограммист\nПонять алгоритм\nМьютекс, хеш-таблица\n")
    )
    assert cli.main(["init"]) == 0
    assert "Для кого" in capsys.readouterr().out
    config = brainlint.load_config("brainlint.yaml")
    persona = config.require_personas().primary
    assert (config.lang, persona.stereotype, persona.goal) == (
        "ru",
        "Программист",
        "Понять алгоритм",
    )
    concept = next(c for c in config.personas.concepts.values() if c.label == "Мьютекс")
    assert list(persona.overlay.values()) == [2, 2]

    article = Path("test.md")
    article.write_text("Вызовите `Мьютекс`.")
    fixture = {
        "extractions": [
            {
                "text": article.read_text(),
                "extraction": {"used": [{"concept": concept.id, "surface": "Мьютекс"}]},
            }
        ]
    }
    Path("record.json").write_text(json.dumps(fixture))
    replay = {"backend": "replay", "fixtures": "record.json"}
    # Add only replay settings to the reader written by init.
    path = Path("brainlint.yaml")
    settings = yaml.safe_load(path.read_text())
    path.write_text(yaml.safe_dump({**settings, "llm": replay}, allow_unicode=True))
    assert cli.main(["check", str(article), "--format", "json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["texts"][0]["summary"]["lang"] == "ru"

    # Explicit config and its relative fixture outrank the discovered config.
    other = Path("other")
    other.mkdir()
    (other / "record.json").write_text(json.dumps(fixture))
    Path("record.json").unlink()
    explicit = other / "custom.yaml"
    explicit.write_text(yaml.safe_dump({"llm": replay, "lang": "ru"}))
    assert (
        cli.main(
            ["check", str(article), "--config", str(explicit), "--lang", "en", "--format", "json"]
        )
        == 1
    )
    result = json.loads(capsys.readouterr().out)
    assert result["texts"][0]["summary"]["lang"] == "en"
    assert result["diagnostics"][0]["rule_id"] == "LOD003"

    # Library calls inherit no working-directory settings.
    assert brainlint.load_config().lang == "en"
    with pytest.raises(brainlint.BackendError, match="OPENAI_API_KEY"):
        brainlint.check_text(article.read_text())
