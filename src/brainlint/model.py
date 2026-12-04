"""Core data model shared by the splitter, the pipeline layers and the reports.

Offsets are character (code point) offsets into the source text as read from disk with
``newline=""``, so ``source[start:end]`` is the original slice of a sentence.
"""

from __future__ import annotations

from enum import IntEnum, StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ConceptId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")]
"""Canonical concept id: ASCII snake_case, e.g. ``event_loop``."""

PersonaId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]*$")]

Span = tuple[int, int]
"""Half-open ``[start, end)`` character range in the source text."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Text -----------------------------------------------------------------------------------


class Section(_Model):
    """A heading-delimited part of the document. Section 0 is the text before any heading."""

    id: int
    title: str | None = None
    level: int = Field(0, ge=0, le=6)
    span: Span | None = None
    """Span of the heading text, ``None`` for section 0."""


class Sentence(_Model):
    id: str
    text: str
    """Sentence text with line breaks and markdown line prefixes collapsed to single spaces."""
    span: Span
    section: int


class Document(_Model):
    path: str
    language: str
    sections: list[Section]
    sentences: list[Sentence]


# --- Reader persona -------------------------------------------------------------------------


class Mastery(IntEnum):
    UNKNOWN = 0
    HEARD_OF = 1
    OPERATIONAL = 2
    AUTOMATED = 3


class Persona(_Model):
    id: PersonaId
    stereotype: str = Field(min_length=1)
    overlay: dict[ConceptId, Mastery] = Field(default_factory=dict)
    misconceptions: list[str] = Field(default_factory=list)
    load_ceiling: int = Field(ge=1)
    """Max new + cold + bridged elements per step before a step counts as too large."""
    informativeness_floor: float = Field(ge=0)
    """Min information per step before a step counts as too small."""


# --- Layer 1: extraction --------------------------------------------------------------------


class Role(StrEnum):
    DEFINITION = "definition"
    MECHANISM = "mechanism"
    EXAMPLE = "example"
    ANALOGY = "analogy"
    RECAP = "recap"
    TRANSITION = "transition"
    OPEN_QUESTION = "open_question"
    FILLER = "filler"


class ConceptMention(_Model):
    id: ConceptId
    surface: str = ""
    """The words in the sentence that name the concept, if any."""


class Bridge(_Model):
    """A prerequisite the sentence relies on without stating it."""

    requires: ConceptId
    description: str = ""


class Question(_Model):
    id: str = Field(min_length=1)
    text: str


class Extraction(_Model):
    """Structure of one sentence, read against the text so far. No difficulty judgement."""

    introduced: list[ConceptMention] = Field(default_factory=list)
    referenced: list[ConceptMention] = Field(default_factory=list)
    missing_bridges: list[Bridge] = Field(default_factory=list)
    role: Role | None = None
    questions_opened: list[Question] = Field(default_factory=list)
    questions_closed: list[str] = Field(default_factory=list)
    """Ids of previously opened questions this sentence answers."""


# --- Reader state ---------------------------------------------------------------------------


class ConceptState(_Model):
    level: Mastery
    activation: float = Field(1.0, ge=0, le=1)
    last_seen: str | None = None
    """Id of the sentence that last mentioned the concept."""


class Relation(_Model):
    source: ConceptId
    target: ConceptId
    kind: str


class OpenQuestion(_Model):
    id: str
    text: str
    opened_at: str


class ReaderState(_Model):
    persona_id: str
    concepts: dict[ConceptId, ConceptState] = Field(default_factory=dict)
    relations: list[Relation] = Field(default_factory=list)
    open_questions: list[OpenQuestion] = Field(default_factory=list)

    @classmethod
    def from_persona(cls, persona: Persona) -> ReaderState:
        return cls(
            persona_id=persona.id,
            concepts={cid: ConceptState(level=level) for cid, level in persona.overlay.items()},
        )


# --- Layer 2: decisions and findings --------------------------------------------------------


class Verdict(StrEnum):
    OK = "ok"
    REDUNDANT = "redundant"
    TOO_COMPLEX = "too_complex"
    MISSING_BRIDGE = "missing_bridge"
    COLD_REFERENCE = "cold_reference"
    MISCONCEPTION_CLASH = "misconception_clash"
    UNMOTIVATED_ANSWER = "unmotivated_answer"


class Decision(_Model):
    """One persona's verdict on one sentence."""

    verdict: Verdict
    note: str = ""


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class Finding(_Model):
    sentence_id: str
    span: Span
    persona_id: str
    code: Verdict
    message: str
    severity: Severity = Severity.WARNING

    @model_validator(mode="after")
    def _not_ok(self) -> Finding:
        if self.code is Verdict.OK:
            raise ValueError("a finding cannot have code 'ok'")
        return self
