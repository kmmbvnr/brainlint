from __future__ import annotations

import pytest

import brainlint
from brainlint.rules import REGISTRY
from tests.conftest import EN_CONFIG, RU_CONFIG


def test_public_api_names() -> None:
    for name in ["check_text", "analyze_text", "load_config", "REGISTRY", "Diagnostic", "Severity"]:
        assert hasattr(brainlint, name)
    assert brainlint.REGISTRY is REGISTRY
    assert REGISTRY["LOD001"].implemented is True


def test_check_text_with_replay_config(examples) -> None:
    config = brainlint.load_config(
        str(RU_CONFIG),
        overrides={"rules": {"LOD001": {"severity": "error"}, "LOD003": {"severity": "error"}}},
    )
    text = (examples / "ru/hash-table.md").read_text(encoding="utf-8")
    diagnostics = brainlint.check_text(text, config=config, kind="markdown")
    assert [d.rule_id for d in diagnostics] == ["LOD001", "LOD003"]
    assert diagnostics[0].metrics["personas"] == ["novice"]
    assert [d.severity for d in diagnostics] == ["info", "error"]
    assert all(d.path == "<text>" for d in diagnostics)
    assert diagnostics[1].metrics["personas"] == ["novice", "target"]
    assert text[diagnostics[1].start : diagnostics[1].end].startswith("Итак")


def test_analyze_text_returns_the_trace(examples) -> None:
    config = brainlint.load_config(str(EN_CONFIG))
    text = (examples / "en/event-loop.md").read_text(encoding="utf-8")
    analysis = brainlint.analyze_text(text, lang="en", config=config, kind="markdown")
    assert analysis.lang == "en"
    assert [p.persona_id for p in analysis.steps[3].personas] == ["novice", "target", "expert"]
    assert analysis.steps[3].personas[0].rule_ids == ["LOD003"]
    assert analysis.to_dict()["primary"] == "target"


def test_errors() -> None:
    with pytest.raises(brainlint.BackendError, match="OPENAI_API_KEY"):
        brainlint.check_text("Text.")
    with pytest.raises(brainlint.ConfigError, match="lang"):
        brainlint.check_text("Text.", lang="de")
    config = brainlint.load_config(str(EN_CONFIG), overrides={"llm": {"backend": "openai"}})
    with pytest.raises(brainlint.BackendError, match="OPENAI_API_KEY"):
        brainlint.check_text("Text.", config=config)
