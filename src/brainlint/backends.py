"""Interfaces of the two pipeline layers and their backends.

Layer 1 (:class:`Extractor`) turns a sentence into an :class:`~brainlint.models.Extraction`,
once per sentence, shared by all personas (D2). Layer 2 (:class:`Decider`) projects that
extraction onto one persona's state and returns rule signals.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from brainlint.models import (
    Concept,
    Decision,
    Extraction,
    Misconception,
    OpenQuestion,
    Persona,
    ReaderState,
    RuleId,
    Sentence,
    Signal,
)
from brainlint.rules.decider import RuleDecider
from brainlint.sources import STDIN_NAME

if TYPE_CHECKING:
    from brainlint.config import Config


class BackendError(Exception):
    """A backend cannot run: not configured, not implemented, or missing a recording."""


@dataclass(frozen=True)
class EarlierPremise:
    sentence: Sentence
    proposition: str


@dataclass(frozen=True)
class ExtractionContext:
    """What layer 1 may see: the text read so far as canonical state, never later text."""

    language: str
    read_so_far: tuple[Sentence, ...]
    known_concepts: tuple[str, ...]
    """Concept ids the text has introduced or used so far."""
    open_questions: tuple[OpenQuestion, ...]
    vocabulary: tuple[Concept, ...] = ()
    """The union of the personas' concepts: ids, labels and aliases (D11)."""
    new_concepts: tuple[Concept, ...] = ()
    """Concepts outside the vocabulary that the text has brought in so far (``new:<id>``)."""
    misconceptions: tuple[Misconception, ...] = ()
    """The persona-independent misconception watch list (D11)."""
    heading: str | None = None
    section_start: bool = False
    """The sentence is the first one after ``heading``."""
    code: tuple[str, ...] = ()
    """Code blocks shown between the previous sentence and this one (D18)."""
    claims: tuple[str, ...] = ()
    """Atomic claims of the sentences read so far (D20), to judge ``stated_in_text``."""

    prior_premises: tuple[EarlierPremise, ...] = ()
    legacy_questions: tuple[OpenQuestion, ...] | None = None
    """Pre-equivalence open IDs for exact lookup of historical offline recordings."""
    table_row: str = ""
    """Full Markdown table row line when the sentence is a table cell (#395)."""

    def with_new_concepts(self, concepts: tuple[Concept, ...]) -> ExtractionContext:
        return replace(self, new_concepts=concepts)


class Extractor(Protocol):
    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction: ...


class Decider(Protocol):
    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision: ...


class NullExtractor:
    """Zero-cost pass-through extractor used when LunaDecider runs without Layer 1 outputs."""

    def __init__(self, client=None) -> None:
        self.client = client

    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction:
        return Extraction()


class OkDecider:
    """Raises nothing. The decision layer and the rule checks come in the rule issues."""

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        return Decision()


# --- Replay fixtures -------------------------------------------------------------------------

REPLAY_FORMAT = "brainlint-replay/2"


class ReplayMiss(BackendError):
    """No recorded response for a sentence. Replay never falls back to a model."""


class RecordedExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    source: str | None = None
    extraction: Extraction
    prompt_version: str | None = None
    raw: dict | None = None
    """The model's output before canonicalisation, when recorded from a live backend."""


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
    goal_responses: dict[str, dict] = Field(default_factory=dict)
    reader_decisions: dict[str, dict] = Field(default_factory=dict)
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
            merged.goal_responses.update(fixture.goal_responses)
            merged.reader_decisions.update(fixture.reader_decisions)
            if fixture.recorded_with.get("decider") == "luna":
                merged.recorded_with["decider"] = "luna"
            merged.signals.extend(fixture.signals)
        return merged


def recording_source(path: str) -> str:
    """A batch input's identity, independent of the replay working directory."""
    return path if path == STDIN_NAME else str(Path(path).resolve())


def _key(text: str) -> str:
    return " ".join(text.split())


class ReplayExtractor:
    """Repeated identical sentences take the recorded responses in order; the last repeats."""

    def __init__(self, fixture: ReplayFixture, source: str | None = None) -> None:
        self._items: dict[str, list[Extraction]] = defaultdict(list)
        self._used: dict[str, int] = defaultdict(int)
        accepted = {None, source}
        if source is not None:
            accepted.add(recording_source(source))
        for item in fixture.extractions:
            if source is not None and item.source not in accepted:
                continue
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


class Recorder:
    """Wraps an extractor and keeps what it returned, to save as a replay fixture."""

    def __init__(self, inner: Extractor, records: list[RecordedExtraction]) -> None:
        self.inner = inner
        self.records = records

    @property
    def usage(self):  # forwarded so the summary still reports calls and cost
        return getattr(self.inner, "usage", None)

    def extract(self, sentence: Sentence, context: ExtractionContext) -> Extraction:
        extraction = self.inner.extract(sentence, context)
        self.records.append(
            RecordedExtraction(
                text=sentence.text,
                extraction=extraction,
                raw=getattr(self.inner, "last_raw", None),
                prompt_version=getattr(self.inner, "last_prompt_version", None),
            )
        )
        return extraction


def save_recording(
    path: str | Path,
    records: list[RecordedExtraction],
    *,
    source: str,
    config: Config,
    goal_responses: dict | None = None,
    reader_decisions: dict | None = None,
    decider_kind: str | None = None,
) -> None:
    provenance = {
        "backend": config.backend,
        "decider": decider_kind or config.decider,
        "lang": config.lang,
        "date": date.today().isoformat(),
    }
    if config.backend == "openai":
        from brainlint.llm import offline_version, version_label
        from brainlint.prompts import PROMPT_VERSION

        versions = sorted({r.prompt_version for r in records if r.prompt_version})
        provenance |= {
            "model": str(config.llm["model"]),
            "prompt_version": version_label(versions, offline_version() or PROMPT_VERSION),
            "reasoning_effort": str(config.llm.get("reasoning_effort")),
        }
    fixture = ReplayFixture(
        source=source,
        recorded_with=provenance,
        extractions=records,
        goal_responses=goal_responses or {},
        reader_decisions=reader_decisions or {},
    )
    Path(path).write_text(
        fixture.model_dump_json(indent=2, exclude_none=True) + "\n", encoding="utf-8"
    )


def build_decider(config: Config, *, extractor: Extractor | None = None) -> Decider:
    """Use recorded decisions when present, otherwise compute them via the configured decider."""
    if config.backend == "replay":
        return build_backends(config)[1]
    if config.decider == "luna":
        client = getattr(extractor, "client", None)
        if extractor is not None and client is None and not config.decider_explicit:
            return RuleDecider(config)
        if client is not None:
            from brainlint.goals import DecisionsBackend
            from brainlint.reader_decider import LunaDecider

            goal = DecisionsBackend(
                config.llm["pricing"],
                client=client,
                vote_k=int(config.llm.get("decisions_vote_k", 1)),
            )
            return LunaDecider(config, client=client, goal=goal)
        return build_backends(config)[1]
    if config.uses_decisions:
        return build_backends(config)[1]
    return RuleDecider(config)


def build_backends(
    config: Config, *, source: str | None = None, need_extraction: bool = True
) -> tuple[Extractor, Decider]:
    """The extractor and decider selected by ``llm.backend`` and ``decider``."""
    from brainlint.goals import DecisionsBackend
    from brainlint.reader_decider import LunaDecider

    enabled = config.uses_decisions
    pricing = config.llm["pricing"]
    if config.backend == "openai":
        from brainlint.llm import make_openai_client, make_openai_extractor

        if config.decider == "luna":
            vote_k = int(config.llm.get("decisions_vote_k", 1))
            if not need_extraction:
                client = make_openai_client(config.llm)
                goal = DecisionsBackend(pricing, client=client, vote_k=vote_k)
                return NullExtractor(client=client), LunaDecider(config, client=client, goal=goal)
            extractor = make_openai_extractor(config.llm)
            goal = DecisionsBackend(pricing, client=extractor.client, vote_k=vote_k)
            return extractor, LunaDecider(config, client=extractor.client, goal=goal)
        extractor = make_openai_extractor(config.llm)
        goal = DecisionsBackend(pricing, client=extractor.client) if enabled else None
        return extractor, RuleDecider(config, goal)
    if config.backend == "replay":
        fixtures = config.llm.get("fixtures")
        if not fixtures:
            raise BackendError(
                "the replay backend needs recorded responses: set llm.fixtures in the config "
                "or pass --fixtures DIR"
            )
        fixture = ReplayFixture.load_all(fixtures)
        has_luna = bool(fixture.reader_decisions) or fixture.recorded_with.get("decider") == "luna"
        if config.decider == "luna":
            if has_luna:
                goal = DecisionsBackend(pricing, recordings=fixture.goal_responses)
                return ReplayExtractor(fixture, source), LunaDecider(
                    config, goal=goal, recordings=fixture.reader_decisions
                )
            if config.decider_explicit:
                raise BackendError(
                    "replay fixture has no recorded luna decisions: re-record with --record "
                    "or pass --decider code"
                )
        if enabled:
            goal = DecisionsBackend(pricing, recordings=fixture.goal_responses)
            return ReplayExtractor(fixture, source), RuleDecider(config, goal)
        return ReplayExtractor(fixture, source), (
            ReplayDecider(fixture) if fixture.signals else RuleDecider(config)
        )
    raise BackendError(f"unknown backend {config.backend!r}")
