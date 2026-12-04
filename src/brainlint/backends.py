"""Interfaces of the two pipeline layers and their backends.

Layer 1 (:class:`Extractor`) turns a sentence into an :class:`~brainlint.models.Extraction`,
once per sentence, shared by all personas (D2). Layer 2 (:class:`Decider`) projects that
extraction onto one persona's state and returns rule signals.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from brainlint.models import (
    Decision,
    Extraction,
    OpenQuestion,
    Persona,
    ReaderState,
    RuleId,
    Sentence,
    Signal,
)

if TYPE_CHECKING:
    from brainlint.config import Config


class BackendError(Exception):
    """A backend cannot run: not configured, not implemented, or missing a recording."""


@dataclass(frozen=True)
class ExtractionContext:
    """What layer 1 may see: the text read so far as canonical state, never later text."""

    language: str
    read_so_far: tuple[Sentence, ...]
    known_concepts: tuple[str, ...]
    open_questions: tuple[OpenQuestion, ...]


class Extractor(Protocol):
    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction: ...


class Decider(Protocol):
    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision: ...


# --- Replay fixtures -------------------------------------------------------------------------

REPLAY_FORMAT = "brainlint-replay/1"


class ReplayMiss(BackendError):
    """No recorded response for a sentence. Replay never falls back to a model."""


class RecordedExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    extraction: Extraction


class RecordedSignal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    persona_id: str
    rule_id: RuleId
    note: str = ""


class ReplayFixture(BaseModel):
    """Recorded layer responses for one text, matched by sentence text."""

    model_config = ConfigDict(extra="forbid")
    format: str = Field(REPLAY_FORMAT, pattern=f"^{REPLAY_FORMAT}$")
    source: str = ""
    recorded_with: dict[str, str] = Field(default_factory=dict)
    """Provenance, e.g. ``{"model": "...", "date": "..."}`` or ``{"model": "hand-written"}``."""
    extractions: list[RecordedExtraction] = Field(default_factory=list)
    signals: list[RecordedSignal] = Field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> ReplayFixture:
        try:
            return cls.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))
        except OSError as exc:
            raise BackendError(f"{path}: {exc.strerror}") from None
        except (ValueError, ValidationError) as exc:
            raise BackendError(f"{path}: invalid replay fixture: {exc}") from None

    @classmethod
    def load_all(cls, path: str | Path) -> ReplayFixture:
        """One fixture file, or every ``*.json`` under a directory merged into one."""
        path = Path(path)
        if not path.is_dir():
            return cls.load(path)
        merged = cls(source=str(path))
        for file in sorted(path.rglob("*.json")):
            fixture = cls.load(file)
            merged.extractions.extend(fixture.extractions)
            merged.signals.extend(fixture.signals)
        return merged


def _key(text: str) -> str:
    return " ".join(text.split())


class ReplayExtractor:
    """Repeated identical sentences take the recorded responses in order; the last repeats."""

    def __init__(self, fixture: ReplayFixture) -> None:
        self._items: dict[str, list[Extraction]] = defaultdict(list)
        self._used: dict[str, int] = defaultdict(int)
        for item in fixture.extractions:
            self._items[_key(item.text)].append(item.extraction)

    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction:
        key = _key(sentence.text)
        found = self._items.get(key)
        if not found:
            raise ReplayMiss(f"no recorded extraction for {sentence.id}: {sentence.text!r}")
        index = min(self._used[key], len(found) - 1)
        self._used[key] += 1
        return found[index]


class ReplayDecider:
    """Replays recorded signals. A sentence with none for a persona is ok for that persona."""

    def __init__(self, fixture: ReplayFixture) -> None:
        self._signals: dict[tuple[str, str], list[Signal]] = defaultdict(list)
        for item in fixture.signals:
            signal = Signal(rule_id=item.rule_id, note=item.note)
            self._signals[(_key(item.text), item.persona_id)].append(signal)

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        return Decision(signals=list(self._signals.get((_key(sentence.text), persona.id), [])))


def build_backends(config: Config) -> tuple[Extractor, Decider]:
    """The extractor and decider selected by ``llm.backend``."""
    if config.backend == "replay":
        fixtures = config.llm.get("fixtures")
        if not fixtures:
            raise BackendError(
                "the replay backend needs recorded responses: set llm.fixtures in the config "
                "or pass --fixtures DIR"
            )
        fixture = ReplayFixture.load_all(fixtures)
        return ReplayExtractor(fixture), ReplayDecider(fixture)
    raise BackendError(
        f"the {config.backend} backend is not implemented yet (#5); use --backend replay "
        "with recorded fixtures"
    )
