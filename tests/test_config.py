from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from brainlint.config import ConfigError, load_config, load_defaults
from brainlint.diagnostics import Severity
from brainlint.rules import REGISTRY

RULE_IDS = {
    "LOD001",
    "LOD002",
    "LOD003",
    "MEM001",
    "RED001",
    "RED002",
    "MIS001",
    "QUD001",
    "QUD002",
    "QUD003",
    "REF001",
}


def write(tmp_path: Path, data: dict) -> str:
    path = tmp_path / "brainlint.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return str(path)


PERSONAS = [{"id": "target", "stereotype": "x", "load_ceiling": 2, "informativeness_floor": 0}]


def test_registry_reserves_all_rules() -> None:
    assert set(REGISTRY) == RULE_IDS
    assert all(rule.implemented for rule in REGISTRY.values())
    assert set(load_defaults()["rules"]) == RULE_IDS


def test_defaults() -> None:
    config = load_config()
    assert config.lang == "en"
    assert config.backend == "openai"
    assert config.require_personas().ids == ["target"]
    assert config.require_personas().primary.overlay == {}
    assert config.llm["api_key_env"] == "OPENAI_API_KEY"
    assert {r for r in RULE_IDS if config.rule(r).enabled} == {"MIS001", "LOD002", "LOD003"}
    assert {r for r in RULE_IDS if not config.rule(r).enabled} == {
        "LOD001",
        "MEM001",
        "RED001",
        "RED002",
        "QUD001",
        "QUD002",
        "QUD003",
        "REF001",
    }
    with pytest.raises(ConfigError, match="no personas configured"):
        load_config(overrides={"personas": []}).require_personas()


def test_file_then_overrides(tmp_path) -> None:
    path = write(
        tmp_path,
        {
            "lang": "en",
            "personas": PERSONAS,
            "llm": {"backend": "replay", "fixtures": "fx"},
            "rules": {"RED001": {"enabled": False}, "LOD001": {"severity": "error"}},
        },
    )
    config = load_config(path)
    assert config.lang == "en"
    assert config.personas.primary.id == "target"
    assert config.llm["fixtures"] == str(tmp_path / "fx")  # relative to the config file
    assert not config.rule("RED001").enabled
    assert config.rule("LOD001").severity is Severity.ERROR
    overridden = load_config(path, overrides={"lang": "ru", "llm": {"fixtures": "cli/fx"}})
    assert overridden.lang == "ru"
    assert overridden.llm["fixtures"] == "cli/fx"  # flags are relative to the working directory
    assert overridden.llm["backend"] == "replay"
    again = config.with_overrides({"lang": "ru"}, known_rules=set(REGISTRY))
    assert (again.lang, again.backend) == ("ru", "replay")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"lang": "de"}, "lang must be one of en, ru"),
        ({"langs": "en"}, r"unknown key\(s\) in .*: langs"),
        ({"llm": {"backend": "local"}}, "llm.backend must be one of openai, replay"),
        ({"llm": {"api_key": "sk-..."}}, r"unknown key\(s\) in llm: api_key"),
        ({"rules": {"XYZ001": {}}}, r"unknown rule id\(s\) in config: XYZ001"),
        ({"rules": {"LOD001": {"enable": True}}}, r"unknown key\(s\) in rules.LOD001: enable"),
        ({"rules": {"LOD001": {"severity": "fatal"}}}, "severity must be one of"),
        ({"rules": {"LOD001": {"enabled": "yes"}}}, "enabled must be true or false"),
        ({"personas": [{"id": "novice"}]}, "personas: .*stereotype"),
    ],
)
def test_invalid_config(tmp_path, data: dict, message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_config(write(tmp_path, data))


def test_unreadable_config(tmp_path) -> None:
    with pytest.raises(ConfigError, match="No such file"):
        load_config(str(tmp_path / "missing.yaml"))
    bad = tmp_path / "bad.yaml"
    bad.write_text("rules: [", encoding="utf-8")
    with pytest.raises(ConfigError, match="invalid YAML"):
        load_config(str(bad))


@pytest.mark.parametrize(
    "rule_id",
    ["LOD001", "MEM001", "RED001", "RED002", "QUD001", "QUD002", "QUD003", "REF001"],
)
def test_config_enabled_true_restores_each_experimental_rule(tmp_path, rule_id: str) -> None:
    assert not load_config().rule(rule_id).enabled
    path = write(
        tmp_path,
        {
            "lang": "en",
            "personas": PERSONAS,
            "rules": {rule_id: {"enabled": True}},
        },
    )
    restored = load_config(path)
    assert restored.rule(rule_id).enabled
    other_experimental = {
        "LOD001",
        "MEM001",
        "RED001",
        "RED002",
        "QUD001",
        "QUD002",
        "QUD003",
        "REF001",
    } - {rule_id}
    assert all(not restored.rule(r).enabled for r in other_experimental)
