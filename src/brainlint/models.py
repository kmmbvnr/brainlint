"""Data model shared by the splitter, the pipeline layers and the reports.

Offsets are code-point offsets into the original text (BOM removed), as in
:mod:`brainlint.diagnostics`.
"""

from __future__ import annotations

from enum import IntEnum, StrEnum
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_serializer,
    model_validator,
)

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
    protected_sentence_cut: bool = Field(default=False, exclude=True)
    protected_table_entry: bool = Field(default=False, exclude=True)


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

    def vocabulary(self) -> list[Concept]:
        """The concept vocabulary for extraction: ``concepts``, plus overlay ids it lacks (D11)."""
        vocabulary = dict(self.concepts)
        for persona in self.personas:
            for concept_id in persona.overlay:
                vocabulary.setdefault(concept_id, Concept(id=concept_id))
        return list(vocabulary.values())

    def misconceptions(self) -> list[Misconception]:
        """The persona-independent watch list: the union of all misconceptions (D11)."""
        seen: dict[str, Misconception] = {}
        for persona in self.personas:
            for item in persona.misconceptions:
                seen.setdefault(item.id, item)
        return list(seen.values())


# --- Layer 1: extraction --------------------------------------------------------------------

NEW_PREFIX = "new:"

ConceptRef = Annotated[str, StringConstraints(pattern=r"^(?:new:)?[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")]
"""A vocabulary concept id, or ``new:<id>`` for a concept outside the personas' vocabulary
(level 0 for every persona, D11)."""


class Role(StrEnum):
    DEFINITION = "definition"
    MECHANISM = "mechanism"
    EXAMPLE = "example"
    ANALOGY = "analogy"
    RECAP = "recap"
    TRANSITION = "transition"
    OPEN_QUESTION = "open_question"
    FILLER = "filler"
    # D12
    INSTRUCTION = "instruction"
    CLAIM = "claim"
    MOTIVATION = "motivation"
    PARAPHRASE = "paraphrase"


class Reference(_Model):
    """A concept the sentence introduces or uses."""

    concept: ConceptRef
    surface: str = ""
    """The words of the sentence that refer to the concept ("the loop", "it")."""
    named: bool = True
    """The concept's name or an alias appears; false for "this mechanism", "it" (D11, D13)."""
    span: Span | None = None
    """Offsets of ``surface`` in the original text; set by the pipeline, not by the model."""


class Prerequisite(_Model):
    """A step the sentence relies on, stated in the text or not (D11, review 2)."""

    concept: ConceptRef
    target: str | None = None
    given: str | None = None
    proposition: str = ""
    stated_in_text: bool
    candidate_outputs: list[ConceptRef] = Field(default_factory=list)

    @model_serializer(mode="wrap")
    def _serialize(self, handler):
        data = handler(self)
        if not self.candidate_outputs:
            data.pop("candidate_outputs", None)
        return data

    def prior_level(self, state: ReaderState) -> Mastery:
        return state.level(self.concept)


class ObservationBridge(Prerequisite):
    """Knowing the observation alone does not explain the inferred outcome."""

    observation_concept: ConceptRef

    def prior_level(self, state: ReaderState) -> Mastery:
        return min(state.level(self.observation_concept), state.level(self.concept))


class TaskMapping(Prerequisite):
    """An unverified operation for a named result, derived after extraction."""

    candidate_claim: str = Field(default="", exclude=True)

    def prior_level(self, state: ReaderState) -> Mastery:
        if len(self.candidate_outputs) >= 2:
            # Knowing every candidate convention still cannot select an unspecified output.
            return Mastery.UNKNOWN
        item = state.concepts.get(self.concept)
        if item and item.operational_at:
            # Example exposure alone does not establish this particular mapping.
            return Mastery.UNKNOWN
        return state.level(self.concept)


class Question(_Model):
    bibliography_span: Span | None = None
    id: str = Field(min_length=1)
    text: str
    deferred_quote: str | None = None
    equivalent_to: str | None = None

    @model_serializer(mode="wrap")
    def _serialize(self, handler):
        data = handler(self)
        if self.deferred_quote is None:
            data.pop("deferred_quote", None)
        if self.equivalent_to is None:
            data.pop("equivalent_to", None)
        return data


class MisconceptionHit(_Model):
    """How the sentence relates to an item of the misconception watch list (D11, review 12)."""

    id: str
    relation: Literal["contradicts", "addresses"]


class PremiseRepair(_Model):
    earlier: str
    premise: str
    evidence: str


class QuestionAnswer(_Model):
    question_id: str = Field(min_length=1)
    evidence: str


class ExperimentObservation(_Model):
    stage: Literal["evaluation", "method", "observations", "limits", "proposal"]
    quote: str


class Extraction(_Model):
    """Structure of one sentence, read against the text so far. No difficulty judgement (D1).

    The contract of D11, D12, D18 and D20: concepts introduced (defined or explained here) vs
    used as known, prerequisites with ``stated_in_text``, questions, misconception relations and
    atomic claims.
    """

    role: Role | None = None
    experiment: ExperimentObservation | None = None
    introduced: list[Reference] = Field(default_factory=list)
    used: list[Reference] = Field(default_factory=list)
    prerequisites: list[Prerequisite] = Field(default_factory=list)
    questions_opened: list[Question] = Field(default_factory=list)
    questions_closed: list[str] = Field(default_factory=list)
    """Ids of previously opened questions this sentence answers."""
    misconceptions: list[MisconceptionHit] = Field(default_factory=list)
    claims: list[str] = Field(default_factory=list)
    """Short canonical propositions the sentence asserts (D20)."""

    repairs: list[PremiseRepair] | None = None
    answers: list[QuestionAnswer] | None = None
    disposable_aside: bool = False

    @model_serializer(mode="wrap")
    def _serialize(self, handler):
        data = handler(self)
        if self.repairs is None:
            data.pop("repairs", None)  # Preserve the original replay format for legacy rows.
        if self.answers is None:
            data.pop("answers", None)
        if not self.disposable_aside:
            data.pop("disposable_aside", None)
        return data

    def concept_ids(self) -> list[str]:
        """Distinct concepts the sentence introduces or uses, in order of appearance."""
        return list(dict.fromkeys(r.concept for r in (*self.introduced, *self.used)))


# --- Reader state ---------------------------------------------------------------------------


class ConceptState(_Model):
    level: Mastery
    activation: float = 1.0
    cold: bool = False
    surface: str = ""
    taught: bool = False
    last_step: int = 0
    last_named_step: int = Field(default=0, exclude=True)
    """Step of the last grounded name exposure before this term was taught."""
    mentions: list[float] = Field(default_factory=list)
    operational_at: Sentence | None = Field(default=None, exclude=True)
    """First example that raised mastery to operational. Reporting only, outside model inputs."""
    last_seen: str | None = None
    """Id of the sentence that last mentioned the concept."""


class Relation(_Model):
    source: ConceptId
    target: ConceptId
    kind: str


class OpenQuestion(_Model):
    bibliography_span: Span | None = None
    id: str
    text: str
    opened_at: str


class ReaderState(_Model):
    persona_id: str
    previous_role: Role | None = None
    beliefs: set[str] = Field(default_factory=set)
    claims: set[str] = Field(default_factory=set)
    unmotivated_run: bool = False
    concepts: dict[ConceptRef, ConceptState] = Field(default_factory=dict)
    relations: list[Relation] = Field(default_factory=list)
    open_questions: list[OpenQuestion] = Field(default_factory=list)

    @classmethod
    def from_persona(cls, persona: Persona) -> ReaderState:
        return cls(
            persona_id=persona.id,
            beliefs={item.id for item in persona.misconceptions},
            concepts={cid: ConceptState(level=level) for cid, level in persona.overlay.items()},
        )

    def premise_level(self, pre: Prerequisite) -> Mastery:
        return pre.prior_level(self)

    def premise_basis(self, pre: Prerequisite):
        source = self.concepts[pre.concept].operational_at
        return ("example_assumption" if source else "configured_prior"), source

    def load(self, extraction: Extraction) -> int:
        return sum(self.level(c) < 2 or self.concepts[c].cold for c in extraction.concept_ids())

    def level(self, concept_id: str) -> Mastery:
        state = self.concepts.get(concept_id)
        return state.level if state else Mastery.UNKNOWN


# --- Layer 2: decisions and findings --------------------------------------------------------


class Signal(_Model):
    """One rule the decision layer raises for one persona on one sentence."""

    rule_id: RuleId
    note: str = ""
    concepts: list[str] = Field(default_factory=list)
    object_id: str = ""
    span: Span | None = None
    variant: str = ""
    count: int = 0
    quote: str = ""
    detail: str = ""
    related: list[str] = Field(default_factory=list)


class Decision(_Model):
    """One persona's verdict on one sentence; no signals means ok."""

    candidates: list[Signal] = Field(default_factory=list, exclude=True)
    withdrawn: dict[str, list[str]] = Field(default_factory=dict)
    also: list[RuleId] = Field(default_factory=list)
    signals: list[Signal] = Field(default_factory=list)


class Finding(_Model):
    """A per-persona finding. The linter merges findings into one diagnostic per rule and span."""

    sentence_id: str
    span: Span
    persona_id: str
    rule_id: RuleId
    note: str = ""
