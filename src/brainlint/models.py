"""Data model shared by the splitter, the pipeline layers and the reports.

Offsets are code-point offsets into the original text (BOM removed), as in
:mod:`brainlint.diagnostics`.
"""

from __future__ import annotations

from enum import IntEnum, StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ConceptId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")]
"""Canonical concept id: ASCII snake_case in every language, e.g. ``event_loop``."""

PersonaId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]*$")]
RuleId = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}\d{3}$")]

Span = tuple[int, int]
"""Half-open ``[start, end)`` range in the original text."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Text -----------------------------------------------------------------------------------


class Section(_Model):
    """A heading-delimited part of the text. Section 0 is the text before any heading."""

    id: int
    title: str | None = None
    level: int = Field(0, ge=0, le=6)
    span: Span | None = None
    """Span of the heading text, ``None`` for section 0."""


class Sentence(_Model):
    id: str
    text: str
    """The original text of the sentence, whitespace collapsed, quote markers removed."""
    span: Span
    section: int


# --- Reader persona -------------------------------------------------------------------------


class Mastery(IntEnum):
    UNKNOWN = 0
    HEARD_OF = 1
    OPERATIONAL = 2
    AUTOMATED = 3


class Audience(StrEnum):
    PRIMARY = "primary"
    SECONDARY = "secondary"


class Concept(_Model):
    id: ConceptId
    label: str = ""
    aliases: list[str] = Field(default_factory=list)


class Misconception(_Model):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]+$")
    text: str = Field(min_length=1)


class Persona(_Model):
    id: PersonaId
    stereotype: str = Field(min_length=1)
    goal: str = ""
    """What the reader reads for ("run the example", "review a PR"); used by RED002 (D9)."""
    audience: Audience | None = None
    """Resolved by :class:`PersonaSet`: exactly one persona is primary (D17)."""
    overlay: dict[ConceptId, Mastery] = Field(default_factory=dict)
    misconceptions: list[Misconception] = Field(default_factory=list)
    load_ceiling: int = Field(ge=1)
    """Max new or cold elements per step before a step counts as too large."""
    informativeness_floor: float = Field(ge=0)
    """Min information per step before a step counts as too small."""


DEFAULT_PRIMARY = "target"


class PersonaSet(_Model):
    """Personas with the shared concept vocabulary (D11, D17)."""

    concepts: dict[ConceptId, Concept] = Field(default_factory=dict)
    personas: list[Persona]

    @model_validator(mode="after")
    def _check(self) -> PersonaSet:
        if not self.personas:
            raise ValueError("no personas defined")
        ids = [p.id for p in self.personas]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(f"duplicate persona ids: {', '.join(duplicates)}")
        for concept_id, concept in self.concepts.items():
            if concept.id != concept_id:
                raise ValueError(f"concept {concept_id!r} has a different id {concept.id!r}")
        if self.concepts:
            for persona in self.personas:
                unknown = sorted(set(persona.overlay) - set(self.concepts))
                if unknown:
                    raise ValueError(
                        f"persona {persona.id}: overlay concepts not in concepts: "
                        + ", ".join(unknown)
                    )
        texts: dict[str, str] = {}
        for persona in self.personas:
            for item in persona.misconceptions:
                if texts.setdefault(item.id, item.text) != item.text:
                    raise ValueError(f"misconception id {item.id!r} has two different texts")

        primary = [p.id for p in self.personas if p.audience is Audience.PRIMARY]
        if len(primary) > 1:
            raise ValueError(f"exactly one persona can be primary, got {', '.join(primary)}")
        if not primary:
            default = next((p for p in self.personas if p.id == DEFAULT_PRIMARY), None)
            if default is None or default.audience is Audience.SECONDARY:
                raise ValueError(
                    "mark one persona 'audience: primary' (the default is the persona 'target')"
                )
            primary = [default.id]
        self.personas = [
            p.model_copy(
                update={"audience": Audience.PRIMARY if p.id == primary[0] else Audience.SECONDARY}
            )
            for p in self.personas
        ]
        return self

    @property
    def primary(self) -> Persona:
        return next(p for p in self.personas if p.audience is Audience.PRIMARY)

    @property
    def ids(self) -> list[str]:
        return [p.id for p in self.personas]

    def misconceptions(self) -> list[Misconception]:
        """The persona-independent watch list: the union of all misconceptions (D11)."""
        seen: dict[str, Misconception] = {}
        for persona in self.personas:
            for item in persona.misconceptions:
                seen.setdefault(item.id, item)
        return list(seen.values())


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
    """Structure of one sentence, read against the text so far. No difficulty judgement (D1).

    The schema is a draft; #5 replaces it per D11 and D12.
    """

    introduced: list[ConceptMention] = Field(default_factory=list)
    referenced: list[ConceptMention] = Field(default_factory=list)
    missing_bridges: list[Bridge] = Field(default_factory=list)
    role: Role | None = None
    questions_opened: list[Question] = Field(default_factory=list)
    questions_closed: list[str] = Field(default_factory=list)
    """Ids of previously opened questions this sentence answers."""

    def concept_ids(self) -> list[str]:
        """Distinct concepts the sentence introduces or uses, in order of appearance."""
        return list(dict.fromkeys(m.id for m in (*self.introduced, *self.referenced)))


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

    def level(self, concept_id: str) -> Mastery:
        state = self.concepts.get(concept_id)
        return state.level if state else Mastery.UNKNOWN


# --- Layer 2: decisions and findings --------------------------------------------------------


class Signal(_Model):
    """One rule the decision layer raises for one persona on one sentence."""

    rule_id: RuleId
    note: str = ""


class Decision(_Model):
    """One persona's verdict on one sentence; no signals means ok."""

    signals: list[Signal] = Field(default_factory=list)


class Finding(_Model):
    """A per-persona finding. The linter merges findings into one diagnostic per rule and span."""

    sentence_id: str
    span: Span
    persona_id: str
    rule_id: RuleId
    note: str = ""
