"""Run sentences through the layers, one at a time, in reading order."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from brainlint.backends import Decider, ExtractionContext, Extractor
from brainlint.models import (
    Decision,
    Extraction,
    Finding,
    Mastery,
    OpenQuestion,
    PersonaSet,
    ReaderState,
    Section,
    Sentence,
    Span,
)


@dataclass(frozen=True, slots=True)
class PersonaStep:
    """One persona reading one sentence."""

    persona_id: str
    load: int
    """Distinct concepts introduced or used in the step that this reader knows at level 0-1
    (D13; cold concepts join once activation decay exists)."""
    load_ceiling: int
    decision: Decision

    @property
    def rule_ids(self) -> list[str]:
        return [s.rule_id for s in self.decision.signals]


@dataclass(frozen=True, slots=True)
class SentenceStep:
    sentence: Sentence
    extraction: Extraction
    personas: tuple[PersonaStep, ...]

    def findings(self) -> list[Finding]:
        return [
            Finding(
                sentence_id=self.sentence.id,
                span=self.sentence.span,
                persona_id=step.persona_id,
                rule_id=signal.rule_id,
                note=signal.note,
            )
            for step in self.personas
            for signal in step.decision.signals
        ]


@dataclass
class _TextState:
    """Reader-independent state of the text read so far (what layer 1 may see)."""

    read: list[Sentence] = field(default_factory=list)
    concepts: dict[str, None] = field(default_factory=dict)
    questions: dict[str, OpenQuestion] = field(default_factory=dict)
    claims: list[str] = field(default_factory=list)

    def advance(self, sentence: Sentence, extraction: Extraction) -> None:
        self.read.append(sentence)
        self.claims.extend(extraction.claims)
        for concept_id in extraction.concept_ids():
            self.concepts.setdefault(concept_id)
        for question_id in extraction.questions_closed:
            self.questions.pop(question_id, None)
        for question in extraction.questions_opened:
            self.questions[question.id] = OpenQuestion(
                id=question.id, text=question.text, opened_at=sentence.id
            )


def locate(text: str, span: Span, surface: str) -> Span | None:
    """Offsets of ``surface`` inside ``text[span]``, ignoring case and line breaks."""
    words = surface.split()
    if not text or not words:
        return None
    pattern = r"\s+".join(map(re.escape, words))
    match = re.compile(pattern, re.IGNORECASE).search(text, span[0], span[1])
    return (match.start(), match.end()) if match else None


def _with_spans(extraction: Extraction, text: str, span: Span) -> Extraction:
    def place(refs):
        return [r.model_copy(update={"span": locate(text, span, r.surface)}) for r in refs]

    return extraction.model_copy(
        update={"introduced": place(extraction.introduced), "used": place(extraction.used)}
    )


def run(
    sentences: Sequence[Sentence],
    personas: PersonaSet,
    extractor: Extractor,
    decider: Decider,
    language: str,
    *,
    sections: Sequence[Section] = (),
    code_blocks: Sequence[Span] = (),
    text: str = "",
) -> Iterator[SentenceStep]:
    """Yield one step per sentence.

    Persona states start from the overlay. Updating them (mastery, decay, D13) and window
    aggregation (D15, D16) are later issues; each signal becomes a finding directly.
    """
    vocabulary = tuple(personas.vocabulary())
    watch_list = tuple(personas.misconceptions())
    titles = {s.id: s.title for s in sections}
    text_state = _TextState()
    states = {p.id: ReaderState.from_persona(p) for p in personas.personas}
    previous_end = 0
    previous_section: int | None = None
    for sentence in sentences:
        code = tuple(
            text[start:end].strip()
            for start, end in code_blocks
            if start >= previous_end and end <= sentence.span[0]
        )
        context = ExtractionContext(
            language=language,
            read_so_far=tuple(text_state.read),
            known_concepts=tuple(text_state.concepts),
            open_questions=tuple(text_state.questions.values()),
            vocabulary=vocabulary,
            misconceptions=watch_list,
            heading=titles.get(sentence.section),
            section_start=sentence.section != previous_section and sentence.section != 0,
            code=code,
            claims=tuple(text_state.claims),
        )
        extraction = _with_spans(extractor.extract(sentence, context), text, sentence.span)
        concept_ids = extraction.concept_ids()
        steps = []
        for persona in personas.personas:
            state = states[persona.id]
            load = sum(1 for c in concept_ids if state.level(c) <= Mastery.HEARD_OF)
            steps.append(
                PersonaStep(
                    persona_id=persona.id,
                    load=load,
                    load_ceiling=persona.load_ceiling,
                    decision=decider.decide(sentence, extraction, persona, state),
                )
            )
        text_state.advance(sentence, extraction)
        previous_end, previous_section = sentence.span[1], sentence.section
        yield SentenceStep(sentence, extraction, tuple(steps))
