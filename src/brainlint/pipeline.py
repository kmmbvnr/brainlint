"""Run sentences through the layers, one at a time, in reading order."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from brainlint.backends import Decider, ExtractionContext, Extractor
from brainlint.config import MemoryParameters, load_defaults
from brainlint.models import (
    Decision,
    Extraction,
    Finding,
    OpenQuestion,
    PersonaSet,
    ReaderState,
    Section,
    Sentence,
    Span,
)
from brainlint.reader import advance, prepare, word_count


@dataclass(frozen=True, slots=True)
class PersonaStep:
    """One persona reading one sentence."""

    persona_id: str
    load: int
    """Distinct concepts introduced or used in the step that this reader knows at level 0-1
    or must reactivate after a gap (D13/D22)."""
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

    heading_question: OpenQuestion | None = None

    def findings(self) -> list[Finding]:
        return [
            Finding(
                sentence_id=self.sentence.id,
                span=signal.span or self.sentence.span,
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
    memory: MemoryParameters | None = None,
) -> Iterator[SentenceStep]:
    """Score each sentence against the preceding reader state, then apply its evidence."""
    vocabulary = tuple(personas.vocabulary())
    watch_list = tuple(personas.misconceptions())
    titles = {s.id: s.title for s in sections}
    text_state = _TextState()
    states = {p.id: ReaderState.from_persona(p) for p in personas.personas}
    previous_end = 0
    previous_section: int | None = None
    memory = memory or MemoryParameters.model_validate(load_defaults()["memory"])
    rate = memory.reading_rate_wpm_en if language == "en" else memory.reading_rate_wpm_ru
    seconds = 0.0
    for number, sentence in enumerate(sentences, 1):
        code = tuple(
            text[start:end].strip()
            for start, end in code_blocks
            if start >= previous_end and end <= sentence.span[0]
        )
        heading = titles.get(sentence.section) or ""
        section_start = sentence.section != previous_section
        heading_question = None
        if section_start and heading:
            seconds += 60 * word_count(heading) / rate
            if heading.endswith("?") or re.match(r"^(why|почему|зачем)\b", heading, re.I):
                qid = f"heading-{sentence.section}"
                heading_question = OpenQuestion(id=qid, text=heading, opened_at=qid)
                text_state.questions[qid] = heading_question
        seconds += 60 * sum(word_count(block) for block in code) / rate
        end_time = seconds + 60 * word_count(sentence.text) / rate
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
        steps = []
        for persona in personas.personas:
            state = states[persona.id]
            state.open_questions = list(context.open_questions)
            if section_start:
                state.previous_role = None
                state.unmotivated_run = False
            prepare(state, extraction, seconds, number, memory)
            load = state.load(extraction)
            steps.append(
                PersonaStep(
                    persona_id=persona.id,
                    load=load,
                    load_ceiling=persona.load_ceiling,
                    decision=decider.decide(sentence, extraction, persona, state),
                )
            )
            advance(state, persona, sentence, extraction, end_time, number)
        seconds = end_time
        text_state.advance(sentence, extraction)
        previous_end, previous_section = sentence.span[1], sentence.section
        yield SentenceStep(sentence, extraction, tuple(steps), heading_question)
