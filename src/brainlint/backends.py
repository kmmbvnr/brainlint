"""Interfaces of the two pipeline layers and the offline backends.

Layer 1 (:class:`Extractor`) turns a sentence into an :class:`~brainlint.model.Extraction`,
once per sentence, shared by all personas. Layer 2 (:class:`Decider`) projects that extraction
onto one persona's state. Real backends (OpenAI, rules) live elsewhere; this module only holds
what runs without a network.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Generic, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from brainlint.model import (
    Decision,
    Extraction,
    OpenQuestion,
    Persona,
    ReaderState,
    Sentence,
    Verdict,
)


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


class NullExtractor:
    """Returns an empty extraction for every sentence. Lets the CLI run with no fixtures."""

    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction:
        return Extraction()


class OkDecider:
    """Accepts every sentence. Placeholder until the decision layer exists."""

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        return Decision(verdict=Verdict.OK)


# --- Replay fixtures -------------------------------------------------------------------------

REPLAY_FORMAT = "brainlint-replay/1"


class ReplayMiss(LookupError):
    """The fixture has no recorded response for a sentence. Never falls back to the network."""


class RecordedExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    extraction: Extraction


class RecordedDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    persona_id: str
    decision: Decision


class ReplayFixture(BaseModel):
    """Recorded layer responses for one document, keyed by sentence text."""

    model_config = ConfigDict(extra="forbid")
    format: str = Field(REPLAY_FORMAT, pattern=f"^{REPLAY_FORMAT}$")
    source: str = ""
    recorded_with: dict[str, str] = Field(default_factory=dict)
    """Provenance, e.g. ``{"model": "...", "date": "..."}`` or ``{"model": "hand-written"}``."""
    extractions: list[RecordedExtraction] = Field(default_factory=list)
    decisions: list[RecordedDecision] = Field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> ReplayFixture:
        return cls.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def _key(text: str) -> str:
    return " ".join(text.split())


T = TypeVar("T")


@dataclass
class _Queue(Generic[T]):
    """Responses for repeated identical sentences are replayed in order; the last one repeats."""

    items: dict[tuple[str, ...], list[T]] = field(default_factory=lambda: defaultdict(list))
    used: dict[tuple[str, ...], int] = field(default_factory=lambda: defaultdict(int))

    def add(self, key: tuple[str, ...], item: T) -> None:
        self.items[key].append(item)

    def take(self, key: tuple[str, ...]) -> T | None:
        found = self.items.get(key)
        if not found:
            return None
        index = min(self.used[key], len(found) - 1)
        self.used[key] += 1
        return found[index]


class ReplayExtractor:
    def __init__(self, fixture: ReplayFixture) -> None:
        self._queue: _Queue[Extraction] = _Queue()
        for item in fixture.extractions:
            self._queue.add((_key(item.text),), item.extraction)

    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction:
        found = self._queue.take((_key(sentence.text),))
        if found is None:
            raise ReplayMiss(f"no recorded extraction for {sentence.id}: {sentence.text!r}")
        return found


class ReplayDecider:
    """Replays recorded decisions. Sentences without a recording for a persona are ``ok``."""

    def __init__(self, fixture: ReplayFixture) -> None:
        self._queue: _Queue[Decision] = _Queue()
        for item in fixture.decisions:
            self._queue.add((_key(item.text), item.persona_id), item.decision)

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        found = self._queue.take((_key(sentence.text), persona.id))
        return found if found is not None else Decision(verdict=Verdict.OK)
