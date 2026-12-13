"""Configuration: packaged YAML defaults merged with an optional user file.

Adapted from Airlint's ``config.py`` (same owner, MIT; D8). brainlint adds the ``concepts``,
``personas`` and ``llm`` keys.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from brainlint.diagnostics import Severity
from brainlint.lang import LANGUAGES
from brainlint.models import PersonaSet
from brainlint.personas import PersonaError, parse_persona_set

BACKENDS = ("openai", "replay")
DECIDERS = ("luna", "code")


class MemoryParameters(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    reading_rate_wpm_en: float = Field(gt=0)
    reading_rate_wpm_ru: float = Field(gt=0)
    decay_d: float = Field(gt=0)
    hot_window_clauses: int = Field(ge=0)
    activation_threshold: float


class WindowParameters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    late_resolution_sentences: int = Field(ge=0)
    example_sentences: int = Field(ge=0)
    boring_run_sentences: int = Field(ge=1)
    min_section_sentences: int = Field(ge=1)


class ConfigError(Exception):
    """The configuration is invalid."""


@dataclass(frozen=True, slots=True)
class RuleConfig:
    enabled: bool
    severity: Severity | None  # None = the rule's default severity
    params: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Config:
    lang: str
    decider: str
    decider_explicit: bool
    memory: MemoryParameters
    windows: WindowParameters
    personas: PersonaSet | None  # None when the config defines no personas
    llm: dict[str, Any]
    rules: dict[str, RuleConfig]
    raw: dict[str, Any]
    settings: dict[str, Any]

    def rule(self, rule_id: str) -> RuleConfig:
        return self.rules[rule_id]

    @property
    def backend(self) -> str:
        return self.llm["backend"]

    @property
    def uses_decisions(self):
        return self.rule("RED002").enabled or any(
            self.rule(r).enabled and self.rule(r).params["method"] == "decisions"
            for r in ("LOD003", "MIS001", "RED001")
        )

    def require_personas(self) -> PersonaSet:
        if self.personas is None:
            raise ConfigError(
                "no personas configured: add a 'personas:' list to the config file "
                "(see examples/en/brainlint.yaml)"
            )
        return self.personas

    def with_overrides(self, overrides: dict[str, Any], *, known_rules: set[str]) -> Config:
        """A new validated config with ``overrides`` merged over this one."""
        return _configured(merge(self.settings, overrides), known_rules)


def load_defaults() -> dict[str, Any]:
    text = resources.files("brainlint").joinpath("defaults.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge ``override`` into a copy of ``base``. Dicts merge, other values replace."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _read_user_file(path: str) -> dict[str, Any]:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"{path}: {exc.strerror}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    return data


def _check_keys(data: dict[str, Any], allowed: dict[str, Any], where: str) -> None:
    unknown = sorted(set(data) - set(allowed))
    if unknown:
        raise ConfigError(f"unknown key(s) in {where}: {', '.join(map(str, unknown))}")


def _configured(settings: dict[str, Any], known_rules: set[str]) -> Config:
    defaults = load_defaults()
    raw = merge(defaults, settings)

    if raw.get("lang") not in LANGUAGES:
        raise ConfigError(
            f"lang must be one of {', '.join(sorted(LANGUAGES))}, got {raw.get('lang')!r}"
        )
    decider = raw.get("decider")
    if decider not in DECIDERS:
        raise ConfigError(f"decider must be one of {', '.join(DECIDERS)}, got {decider!r}")
    llm = raw.get("llm")
    if not isinstance(llm, dict):
        raise ConfigError("llm must be a mapping")
    _check_keys(llm, defaults["llm"], "llm")
    if type(llm.get("resolution_notices")) is not bool:
        raise ConfigError("llm.resolution_notices must be a boolean")
    if llm.get("backend") not in BACKENDS:
        raise ConfigError(
            f"llm.backend must be one of {', '.join(BACKENDS)}, got {llm.get('backend')!r}"
        )
    for key in (
        "decision_screen_threshold",
        "decision_gate_blocker",
        "decision_gate_covered",
        "decision_gate_resolved",
        "decision_gate_sound",
    ):
        value = llm.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ConfigError(f"llm.{key} must be a number between 0 and 1")
    for key in ("decisions_vote_k", "stage2_vote_k"):
        value = llm.get(key, 1)
        if type(value) is not int or value < 1:
            raise ConfigError(f"llm.{key} must be a positive integer")
    personas = None
    if raw.get("personas"):
        try:
            personas = parse_persona_set(raw["personas"], raw.get("concepts"))
        except PersonaError as exc:
            raise ConfigError(f"personas: {exc}") from None
    elif raw.get("concepts") not in (None, {}) and not isinstance(raw["concepts"], dict):
        raise ConfigError("concepts must be a mapping of concept id to label")

    rules_raw = raw.get("rules") or {}
    unknown = sorted(set(rules_raw) - known_rules)
    if unknown:
        raise ConfigError(f"unknown rule id(s) in config: {', '.join(unknown)}")
    rules: dict[str, RuleConfig] = {}
    for rule_id in known_rules:
        entry = rules_raw.get(rule_id) or {}
        if not isinstance(entry, dict):
            raise ConfigError(f"rules.{rule_id} must be a mapping")
        _check_keys(entry, {"enabled": 0, "severity": 0, "params": 0}, f"rules.{rule_id}")
        enabled = entry.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ConfigError(f"rules.{rule_id}.enabled must be true or false")
        severity = entry.get("severity")
        if severity is not None:
            try:
                severity = Severity(severity)
            except ValueError:
                choices = ", ".join(s.value for s in Severity)
                raise ConfigError(
                    f"rules.{rule_id}.severity must be one of {choices}, got {severity!r}"
                ) from None
        params = entry.get("params") or {}
        if not isinstance(params, dict):
            raise ConfigError(f"rules.{rule_id}.params must be a mapping")
        rules[rule_id] = RuleConfig(enabled=enabled, severity=severity, params=params)
    for rid in ("LOD003", "MIS001", "RED001"):
        if rid not in rules:
            continue
        params = rules[rid].params
        if params.get("method") not in ("code", "decisions"):
            raise ConfigError(f"rules.{rid}.params.method must be code or decisions")
        value = params.get("threshold")
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ConfigError(f"rules.{rid}.params.threshold must be a number between 0 and 1")
    if "RED002" in rules:
        value = rules["RED002"].params.get("threshold")
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise ConfigError("rules.RED002.params.threshold must be a number between 0 and 1")
    try:
        memory = MemoryParameters.model_validate(raw["memory"])
    except ValidationError as exc:
        raise ConfigError(f"memory: {exc}") from None
    try:
        windows = WindowParameters.model_validate(raw["windows"])
    except ValidationError as exc:
        raise ConfigError(f"windows: {exc}") from None
    threshold = rules["QUD003"].params.get("max_open_questions", 3) if "QUD003" in rules else 3
    if type(threshold) is not int or threshold < 1:
        raise ConfigError("max_open_questions must be a positive integer")
    return Config(
        windows=windows,
        memory=memory,
        lang=raw["lang"],
        decider=decider,
        decider_explicit="decider" in settings,
        personas=personas,
        llm=llm,
        rules=rules,
        raw=raw,
        settings=settings,
    )


def _resolve_paths(user: dict[str, Any], path: str) -> dict[str, Any]:
    """Make a relative ``llm.fixtures`` in a config file relative to that file."""
    llm = user.get("llm")
    if isinstance(llm, dict) and isinstance(llm.get("fixtures"), str):
        fixtures = Path(llm["fixtures"])
        if not fixtures.is_absolute():
            user = merge(user, {"llm": {"fixtures": str(Path(path).parent / fixtures)}})
    return user


def load_config(
    path: str | None = None,
    *,
    known_rules: set[str] | None = None,
    overrides: dict[str, Any] | None = None,
) -> Config:
    """Defaults < user file < ``overrides`` (CLI flags). ``known_rules`` defaults to REGISTRY."""
    if known_rules is None:
        from brainlint.rules import REGISTRY

        known_rules = set(REGISTRY)
    settings: dict[str, Any] = {}
    if path is not None:
        user = _read_user_file(path)
        _check_keys(user, load_defaults(), path)
        settings = _resolve_paths(user, path)
    if overrides:
        settings = merge(settings, _drop_none(overrides))
    return _configured(settings, known_rules)


def _drop_none(overrides: dict[str, Any]) -> dict[str, Any]:
    result = {}
    for key, value in overrides.items():
        if isinstance(value, dict):
            value = _drop_none(value)
            if not value:
                continue
        if value is not None:
            result[key] = value
    return result
