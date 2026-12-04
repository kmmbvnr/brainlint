"""brainlint: a prose linter for explanatory texts that simulates readers.

Public API (D8, mirrors Airlint)::

    import brainlint
    config = brainlint.load_config("brainlint.yaml")
    diags = brainlint.check_text("Text.", lang="en", config=config)  # -> list[Diagnostic]
    trace = brainlint.analyze_text("Text.", config=config)  # per sentence, per persona

    from brainlint.rules import REGISTRY
    REGISTRY["LOD001"].implemented  # False while the rule is reserved
"""

from importlib.metadata import version

__version__ = version("brainlint")

from brainlint.backends import BackendError
from brainlint.config import Config, ConfigError, load_config
from brainlint.diagnostics import Diagnostic, Severity
from brainlint.linter import Analysis, analyze, lint
from brainlint.rules import REGISTRY
from brainlint.sources import make_source


def _config(lang: str | None, config: Config | None) -> Config:
    overrides = {"lang": lang} if lang is not None else {}
    if config is None:
        return load_config(known_rules=set(REGISTRY), overrides=overrides)
    return config.with_overrides(overrides, known_rules=set(REGISTRY))


def check_text(
    text: str, lang: str | None = None, config: Config | None = None, kind: str = "text"
) -> list[Diagnostic]:
    """Lint a string and return its diagnostics, sorted by offset.

    ``lang`` is applied over ``config`` (the packaged defaults when it is None). ``kind`` is
    ``"text"`` or ``"markdown"``. Raises :class:`ConfigError` without personas and
    :class:`BackendError` when the configured backend cannot run.
    """
    return lint(make_source("<text>", text, kind), _config(lang, config)).diagnostics


def analyze_text(
    text: str, lang: str | None = None, config: Config | None = None, kind: str = "text"
) -> Analysis:
    """The per-sentence, per-persona trace: ``.steps`` with each persona's load and signals."""
    return analyze(make_source("<text>", text, kind), _config(lang, config))


__all__ = [
    "REGISTRY",
    "Analysis",
    "BackendError",
    "Config",
    "ConfigError",
    "Diagnostic",
    "Severity",
    "__version__",
    "analyze_text",
    "check_text",
    "load_config",
]
