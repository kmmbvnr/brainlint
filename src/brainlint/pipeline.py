"""Run a document through the layers, sentence by sentence."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from brainlint.backends import Decider, ExtractionContext, Extractor
from brainlint.model import (
    Decision,
    Document,
    Extraction,
    Finding,
    OpenQuestion,
    Persona,
    ReaderState,
    Sentence,
    Verdict,
)

MESSAGES = {
    Verdict.REDUNDANT: "Adds nothing new for this reader.",
    Verdict.TOO_COMPLEX: "Too many new or cold elements in one step for this reader.",
    Verdict.MISSING_BRIDGE: "Relies on a step this reader has not been given.",
    Verdict.COLD_REFERENCE: "Refers to a concept this reader has likely forgotten.",
    Verdict.MISCONCEPTION_CLASH: "Collides with something this reader wrongly believes.",
    Verdict.UNMOTIVATED_ANSWER: "Answers a question the text has not raised yet.",
}


@dataclass
class SentenceResult:
    sentence: Sentence
    extraction: Extraction
    decisions: dict[str, Decision]
    findings: list[Finding]


@dataclass
class _TextState:
    """Reader-independent state of the text read so far (what layer 1 may see)."""

    read: list[Sentence] = field(default_factory=list)
    concepts: dict[str, None] = field(default_factory=dict)
    questions: dict[str, OpenQuestion] = field(default_factory=dict)

    def context(self, language: str) -> ExtractionContext:
        return ExtractionContext(
            language=language,
            read_so_far=tuple(self.read),
            known_concepts=tuple(self.concepts),
            open_questions=tuple(self.questions.values()),
        )

    def advance(self, sentence: Sentence, extraction: Extraction) -> None:
        self.read.append(sentence)
        for mention in (*extraction.introduced, *extraction.referenced):
            self.concepts.setdefault(mention.id)
        for question_id in extraction.questions_closed:
            self.questions.pop(question_id, None)
        for question in extraction.questions_opened:
            self.questions[question.id] = OpenQuestion(
                id=question.id, text=question.text, opened_at=sentence.id
            )


def finding_for(sentence: Sentence, persona: Persona, decision: Decision) -> Finding | None:
    if decision.verdict is Verdict.OK:
        return None
    return Finding(
        sentence_id=sentence.id,
        span=sentence.span,
        persona_id=persona.id,
        code=decision.verdict,
        message=decision.note or MESSAGES[decision.verdict],
    )


def run(
    document: Document,
    personas: Sequence[Persona],
    extractor: Extractor,
    decider: Decider,
) -> Iterator[SentenceResult]:
    """Yield one result per sentence, in reading order.

    Persona states start from the overlay. Updating them (mastery, activation decay) and window
    aggregation are later layers; until then each decision is turned into a finding directly.
    """
    text_state = _TextState()
    states = {persona.id: ReaderState.from_persona(persona) for persona in personas}
    for sentence in document.sentences:
        extraction = extractor.extract(sentence, text_state.context(document.language))
        decisions: dict[str, Decision] = {}
        findings: list[Finding] = []
        for persona in personas:
            decision = decider.decide(sentence, extraction, persona, states[persona.id])
            decisions[persona.id] = decision
            if finding := finding_for(sentence, persona, decision):
                findings.append(finding)
        text_state.advance(sentence, extraction)
        yield SentenceResult(sentence, extraction, decisions, findings)
