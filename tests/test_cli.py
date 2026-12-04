from __future__ import annotations

import io
import json
import re
import sys
from dataclasses import fields
from pathlib import Path

import pytest
import yaml

from brainlint import cli
from brainlint.diagnostics import Diagnostic
from tests.conftest import EN_CONFIG, RU_CONFIG

# Airlint's output contract (D8), from airlint/diagnostics.py and airlint/report.py.
AIRLINT_DIAGNOSTIC_FIELDS = {
    "rule_id",
    "severity",
    "message",
    "path",
    "start",
    "end",
    "line",
    "column",
    "end_line",
    "end_column",
    "metrics",
}
AIRLINT_JSON_KEYS = {"version", "diagnostics", "texts"}
AIRLINT_TEXT_KEYS = {"path", "summary"}
AIRLINT_TEXT_LINE = re.compile(
    r"^(?P<path>.+):(?P<line>\d+):(?P<column>\d+): (?P<rule>[A-Z]{3}\d{3}) (?P<message>.+)$"
)

CONFIG = str(EN_CONFIG)


def run(capsys, *argv):
    code = cli.main(["check", *argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_diagnostic_fields_match_airlint() -> None:
    assert {f.name for f in fields(Diagnostic)} == AIRLINT_DIAGNOSTIC_FIELDS


@pytest.mark.parametrize(("lang", "article"), [("en", "event-loop.md"), ("ru", "hash-table.md")])
def test_json_per_language_dir_is_airlint_shaped(capsys, examples, lang, article) -> None:
    config = str(examples / lang / "brainlint.yaml")
    code, out, err = run(capsys, str(examples / lang), "--config", config, "--format", "json")
    assert (code, err) == (1, "")
    data = json.loads(out)
    assert set(data) == AIRLINT_JSON_KEYS
    assert [t["path"] for t in data["texts"]] == [str(examples / lang / article)]
    for text in data["texts"]:
        assert text["summary"]["lang"] == lang
        assert set(text) == AIRLINT_TEXT_KEYS
        assert text["summary"]["sentences"] == 10
        assert text["summary"]["personas"]["ids"] == ["novice", "target", "expert"]
        assert text["summary"]["personas"]["primary"] == "target"
    for diagnostic in data["diagnostics"]:
        assert set(diagnostic) == AIRLINT_DIAGNOSTIC_FIELDS
        assert diagnostic["metrics"]["personas"]
        source = Path(diagnostic["path"]).read_text(encoding="utf-8")
        assert source[diagnostic["start"] : diagnostic["end"]]


def test_english_article_without_configured_language(capsys, tmp_path, examples) -> None:
    settings = yaml.safe_load(EN_CONFIG.read_text(encoding="utf-8"))
    del settings["lang"]
    settings["llm"]["fixtures"] = str(examples / "en/fixtures")
    config = tmp_path / "brainlint.yaml"
    config.write_text(yaml.safe_dump(settings), encoding="utf-8")
    code, out, err = run(
        capsys, str(examples / "en/event-loop.md"), "--config", str(config), "--format", "json"
    )
    assert (code, err) == (1, "")
    assert json.loads(out)["texts"][0]["summary"]["lang"] == "en"


def test_personas_are_merged_into_one_diagnostic(capsys, examples) -> None:
    path = str(examples / "ru/hash-table.md")
    _, out, _ = run(capsys, path, "--config", str(RU_CONFIG), "--format", "json")
    data = json.loads(out)
    (merged,) = [d for d in data["diagnostics"] if d["rule_id"] == "LOD003"]
    assert merged["metrics"]["personas"] == ["novice", "target"]
    assert merged["message"].startswith(
        "Для читателей novice и target термин появляется без объяснения"
    )
    assert merged["severity"] == "warning"  # target is the primary persona (D17)
    assert (merged["line"], merged["column"], merged["end_line"]) == (22, 1, 22)
    matrix = data["texts"][0]["summary"]["personas"]["matrix"]
    last = matrix[-1]
    assert last["sentence"] == "s10"
    assert last["rules"] == {"novice": ["LOD003"], "target": ["LOD003"], "expert": []}


def test_text_format_is_airlint_shaped(capsys, examples) -> None:
    code, out, _ = run(capsys, str(examples / "en/event-loop.md"), "--config", CONFIG)
    assert code == 1
    lines = out.splitlines()
    assert lines[0] == (
        f"{examples / 'en/event-loop.md'}:9:1: LOD001 [warning] Too many new or not-yet-integrated "
        "elements in one step for target: Task queue, asynchronous operation and callback "
        "in one step."
    )
    assert all(AIRLINT_TEXT_LINE.match(line) for line in lines)


@pytest.mark.parametrize("width", [48, 60, 100])
def test_explain_preserves_same_location_findings(capsys, examples, monkeypatch, width):
    monkeypatch.setenv("COLUMNS", str(width))
    code, out, _ = run(capsys, str(examples / "en/event-loop.md"), "--config", CONFIG, "--explain")
    assert code == 1
    lines = out.splitlines()
    assert max(map(len, lines)) <= width
    timeline, details = out.split("Advice by audience")
    if width == 100:
        assert re.search(r"line +novice +target\* +expert +sentence", timeline)
        assert re.search(r"9:1 +\d+/2! LOD003 +\d+/3! LOD001", timeline)
    else:
        assert "9:1  When an asynchronous" in timeline
        assert re.search(r"novice \d+/2! LOD003", timeline)
        assert re.search(r"target\* \d+/3! LOD001", timeline)
    assert details.count("9:1  LOD001 [warning]  target") == 1
    assert details.count("9:1  LOD003 [info]  novice") == 1
    words = " ".join(details.split())
    assert words.count("Define the term at first use for novice.") == 1
    assert words.count("Uses 'callback' and 'asynchronous operation' as if known.") == 1


def test_explain_is_ignored_for_json(capsys, examples) -> None:
    _, out, _ = run(
        capsys, str(examples / "en"), "--config", CONFIG, "--explain", "--format", "json"
    )
    json.loads(out)


@pytest.mark.parametrize(
    ("data", "message"),
    [(b"Unrecorded.", "no recorded extraction"), (bytes([255]), "not valid UTF-8")],
)
def test_stdin_error_names_the_input(capsys, monkeypatch, data, message) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(data)))
    code, _, err = run(capsys, "-", "--config", CONFIG)
    assert code == 2
    assert err.startswith(f"brainlint: error: <stdin>: {message}")


def test_stdin_markdown_and_lang_flag(capsys, monkeypatch, examples) -> None:
    text = (examples / "en/event-loop.md").read_text(encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode())))
    code, out, _ = run(
        capsys, "-", "--stdin-format", "md", "--lang", "ru", "--config", CONFIG, "--format", "json"
    )
    data = json.loads(out)
    assert code == 1
    (text_result,) = data["texts"]
    assert text_result["path"] == "<stdin>"
    assert text_result["summary"]["lang"] == "ru"
    assert text_result["summary"]["sections"] == 3


def test_clean_text_exits_0(capsys, tmp_path, examples) -> None:
    fixtures = tmp_path / "fx.json"
    fixtures.write_text(json.dumps({"extractions": [{"text": "Plain.", "extraction": {}}]}))
    article = tmp_path / "a.txt"
    article.write_text("Plain.", encoding="utf-8")
    code, out, _ = run(capsys, str(article), "--config", CONFIG, "--fixtures", str(fixtures))
    assert (code, out) == (0, "")


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["nope.md"], "OPENAI_API_KEY"),
        (["nope.md", "--config", CONFIG], "nope.md: No such file"),
        (["--config", CONFIG, "--backend", "openai", "X"], "export OPENAI_API_KEY="),
        (["--config", "missing.yaml", "x.md"], "missing.yaml"),
    ],
)
def test_errors_exit_2(capsys, tmp_path, monkeypatch, argv, message) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "X").mkdir()
    (tmp_path / "X" / "a.md").write_text("Text.", encoding="utf-8")
    code, _, err = run(capsys, *argv)
    assert code == 2
    assert message in err


def test_missing_recording_is_an_error_but_other_files_still_run(
    capsys, tmp_path, examples
) -> None:
    article = tmp_path / "a.md"
    article.write_text("Unrecorded sentence.", encoding="utf-8")
    code, out, err = run(capsys, str(article), str(examples / "en"), "--config", CONFIG)
    assert code == 2
    assert "no recorded extraction for s1" in err
    assert "LOD001" in out


def test_usage_errors(capsys) -> None:
    assert cli.main(["check", "x.md", "--lang", "de"]) == 2
    assert cli.main(["check", "x.md", "--backend", "local"]) == 2
    assert cli.main([]) == 2
    capsys.readouterr()


def test_empty_directory(capsys, tmp_path) -> None:
    code, _, err = run(capsys, str(tmp_path), "--config", CONFIG)
    assert code == 2
    assert "no .txt or .md files found" in err


def test_russian_illustrative_notes_and_severity(capsys, examples):
    code, out, err = run(capsys, str(examples / "ru/hash-table.md"), "--config", str(RU_CONFIG))
    assert (code, err) == (1, "")
    assert "[справка] Для читателей novice в одном шаге слишком много новых понятий" in out
    assert (
        "[предупреждение] Для читателей novice и target термин появляется без объяснения: "
        "«Разрешение коллизий» в тексте не объяснялось."
    ) in out


def test_record_only_completed_inputs_and_replay_context(capsys, tmp_path):
    shared = "Inspect the mark."
    missing = "Copy the tag onto a fresh sheet."
    fixture = tmp_path / "contexts.json"
    rows = []
    paths = []
    for name, context in (("a", "envelope"), ("b", "packet"), ("c", "folder")):
        path = str(tmp_path / f"{name}.md")
        paths.append(path)
        intro = f"Open the {context}."
        text = f"{intro} {shared}"
        if name == "b":
            text += f" {missing}"
        Path(path).write_text(text)
        for sentence, claim in ((intro, intro), (shared, f"The mark is on the {context}.")):
            rows.append({"source": path, "text": sentence, "extraction": {"claims": [claim]}})
    fixture.write_text(json.dumps({"extractions": rows}))

    def record(inputs, recordings, output):
        return run(
            capsys,
            *inputs,
            "--backend",
            "replay",
            "--fixtures",
            str(recordings),
            "--format",
            "json",
            "--record",
            str(output),
        )

    saved = tmp_path / "saved.json"
    code, out, err = record(paths, fixture, saved)
    assert code == 2 and paths[1] in err and "s3" in err
    assert [t["path"] for t in json.loads(out)["texts"]] == paths[::2]
    data = json.loads(saved.read_text())
    assert data["source"] == ", ".join(paths[::2])
    expected = [
        (row["source"], row["extraction"]["claims"]) for row in rows if row["source"] != paths[1]
    ]
    assert [(r["source"], r["extraction"]["claims"]) for r in data["extractions"]] == expected

    # Replay both surviving contexts, even in reverse input order.
    copied = tmp_path / "copied.json"
    code, _, err = record(paths[::-2], saved, copied)
    assert code == 0 and not err
    assert [
        (r["source"], r["extraction"]["claims"])
        for r in json.loads(copied.read_text())["extractions"]
    ] == expected[2:] + expected[:2]

    empty = tmp_path / "empty.json"
    code, out, err = record([paths[1]], fixture, empty)
    assert code == 2 and paths[1] in err and "s3" in err
    assert json.loads(out)["texts"] == []
    data = json.loads(empty.read_text())
    assert (data["source"], data["extractions"], data["goal_responses"]) == ("", [], {})


def test_batch_recording_replays_equivalent_paths(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    paths = ["left/guide.md", "right/guide.md"]
    text = "Inspect the mark."
    rows = []
    for path in paths:
        source = Path(path)
        source.parent.mkdir()
        source.write_text(text)
        rows.append({"source": path, "text": text, "extraction": {"claims": [path]}})
    fixture = tmp_path / "input.json"
    fixture.write_text(json.dumps({"extractions": rows}))
    batch = tmp_path / "batch.json"

    def replay(inputs, fixture, output):
        code, _, err = run(
            capsys,
            *inputs,
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--record",
            str(output),
        )
        assert (code, err) == (0, "")

    replay(paths, fixture, batch)
    for path in paths:
        source = tmp_path / path
        for cwd, spelling in [
            (tmp_path, path),
            (tmp_path, str(source)),
            (source.parent, "guide.md"),
        ]:
            monkeypatch.chdir(cwd)
            output = tmp_path / "single.json"
            replay([spelling], batch, output)
            (row,) = json.loads(output.read_text())["extractions"]
            assert row["extraction"]["claims"] == [path]
            assert "source" not in row
