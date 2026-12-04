"""Run sentences through the layers, one at a time, in reading order."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from brainlint.backends import Decider, ExtractionContext, Extractor
from brainlint.canonical import match_key
from brainlint.config import MemoryParameters, load_defaults
from brainlint.diagnostics import LineIndex
from brainlint.models import (
    Decision,
    Extraction,
    Finding,
    OpenQuestion,
    PersonaSet,
    ReaderState,
    Role,
    Section,
    Sentence,
    Span,
)
from brainlint.reader import advance, prepare, word_count
from brainlint.terms import TermEvidence


@dataclass(frozen=True, slots=True)
class PersonaStep:
    """One persona reading one sentence."""

    persona_id: str
    load: int
    """Distinct concepts introduced or used in the step that this reader knows at level 0-1
    or must reactivate after a gap (D13/D22)."""
    load_ceiling: int
    decision: Decision
    reactivated: tuple[str, ...] = ()
    reading_events: tuple[dict, ...] = ()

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


_EVIDENCE_QUESTION = re.compile(
    r"\b(?:how\b[^?]{0,60}?\b(?:tell|know|detect|recognize|verify|determine)|"
    r"what (?:evidence|sign|reading|observation)|как\b[^?]{0,60}?\b"
    r"(?:узнать|определить|заметить|проверить|понять)|по каким признакам)\b",
    re.I,
)
_OBSERVATION = re.compile(
    r"\b(?:visible|observe\w*|reading|display\w*|gauge|thermometer\w*|indicator|"
    r"flag|light|flash\w*|sound\w*|hear\w*|click\w*|measur\w*|видн\w*|"
    r"показани\w*|датчик\w*|индикатор\w*|термометр\w*|слыш\w*|мига\w*)\b",
    re.I,
)
_CONDITION_LINK = re.compile(
    r"\b(?:when|if|unless|indicat\w*|signal\w*|means?|shows?|confirm\w*|"
    r"find out that|implies|при|если|когда|означа\w*|показыва\w*|указыв\w*)\b",
    re.I,
)


def _answers_requested_question(question, sentence):
    request = _EVIDENCE_QUESTION.search(question.text)
    if not request:
        return True
    answer = sentence.text
    if not (_OBSERVATION.search(answer) and _CONDITION_LINK.search(answer)):
        return False
    # Match the requested condition after the question stem. Short anaphoric
    # questions have no explicit condition; the extractor supplies their referent.
    stop = {"that", "there", "still", "this", "whether", "what", "from", "что", "этот"}
    condition = {
        w for w in match_key(question.text[request.end() :]).split() if len(w) > 2 and w not in stop
    }
    return not condition or bool(condition.intersection(match_key(answer).split()))


def _answers_why_heading(question, sentence, extraction, vocabulary):
    """Recover an unrecorded closure from a stated cause and its explained outcome."""
    if not re.match(r"^(why|почему)\b", question.text, re.I) or extraction.role != Role.MECHANISM:
        return False
    premises = {p.concept for p in extraction.prerequisites if p.stated_in_text}
    if not any(ref.concept in premises for ref in extraction.used):
        return False
    # Match the requested outcome to the result clause, not merely to the heading's topic.
    parts = re.split(
        r"\b(?:so|therefore|consequently|поэтому|потому и)\b", sentence.text, maxsplit=1, flags=re.I
    )
    if len(parts) != 2:
        return False
    question_words = " " + match_key(question.text)
    outcome = match_key(parts[1])
    claims = [match_key(claim) for claim in extraction.claims]
    for ref in extraction.introduced:
        surface = match_key(ref.surface)
        if not surface or surface not in outcome or not any(surface in claim for claim in claims):
            continue
        concept = vocabulary.get(ref.concept)
        names = [ref.concept.removeprefix("new:"), ref.surface]
        if concept:
            names.extend([concept.label, *concept.aliases])
        if any(question_words.endswith(" " + key) for name in names if (key := match_key(name))):
            return True
    return False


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
    histories=None,
    experiments=None,
    final_states: dict[str, ReaderState] | None = None,
) -> Iterator[SentenceStep]:
    """Score each sentence against the preceding reader state, then apply its evidence."""
    vocabulary = tuple(personas.vocabulary())
    terms = TermEvidence(vocabulary)
    concepts_by_id = {c.id: c for c in vocabulary}
    watch_list = tuple(personas.misconceptions())
    titles = {s.id: s.title for s in sections}
    text_state = _TextState()
    states = {p.id: ReaderState.from_persona(p) for p in personas.personas}
    previous_end = 0
    previous_section: int | None = None
    memory = memory or MemoryParameters.model_validate(load_defaults()["memory"])
    rate = memory.reading_rate_wpm_en if language == "en" else memory.reading_rate_wpm_ru
    index = LineIndex(text)
    previous_claims = {}
    seconds = 0.0
    for number, sentence in enumerate(sentences, 1):
        if histories:
            for start, end in code_blocks:
                if (
                    previous_end <= start
                    and end <= sentence.span[0]
                    and not text[previous_end:start].strip()
                ):
                    for history in histories.values():
                        history.fence(text[start:end], start, index)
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
        heading_id = f"heading-{sentence.section}"
        pending = text_state.questions.get(heading_id)
        if (
            pending
            and heading_id not in extraction.questions_closed
            and _answers_why_heading(pending, sentence, extraction, concepts_by_id)
        ):
            extraction = extraction.model_copy(
                update={"questions_closed": [*extraction.questions_closed, heading_id]}
            )
        closed = [
            qid
            for qid in extraction.questions_closed
            if qid in text_state.questions
            and _answers_requested_question(text_state.questions[qid], sentence)
        ]
        if closed != extraction.questions_closed:
            extraction = extraction.model_copy(update={"questions_closed": closed})
        steps = []
        for persona in personas.personas:
            state = states[persona.id]
            state.open_questions = list(context.open_questions)
            if section_start:
                state.previous_role = None
                state.unmotivated_run = False
            prepare(state, extraction, seconds, number, memory)
        prepare_predicates = getattr(decider, "prepare_predicates", None)
        if prepare_predicates is not None:
            prepare_predicates(sentence, extraction, personas.personas, states)
        for persona in personas.personas:
            state = states[persona.id]
            load = len(terms.loaded_refs(sentence, extraction, state))
            reading_events = ()
            if histories:
                history = histories[persona.id]
                start = len(history.events)
                history.observe(sentence, extraction, state, index, text, previous_claims)
                reading_events = tuple(history.events[start:])
            steps.append(
                PersonaStep(
                    persona_id=persona.id,
                    load=load,
                    reading_events=reading_events,
                    load_ceiling=persona.load_ceiling,
                    reactivated=tuple(
                        cid
                        for cid in extraction.concept_ids()
                        if cid in state.concepts and state.concepts[cid].cold
                    ),
                    decision=decider.decide(sentence, extraction, persona, state),
                )
            )
            if experiments:
                experiments[persona.id].observe(
                    sentence, extraction, state, index.position(sentence.span[0])[0], heading
                )
            advance(state, persona, sentence, extraction, end_time, number)
        for claim in extraction.claims:
            previous_claims[claim.strip(" .").casefold()] = sentence.id
        seconds = end_time
        text_state.advance(sentence, extraction)
        previous_end, previous_section = sentence.span[1], sentence.section
        yield SentenceStep(sentence, extraction, tuple(steps), heading_question)
    if histories:
        for start, end in code_blocks:
            if start >= previous_end and not text[previous_end:start].strip():
                for history in histories.values():
                    history.fence(text[start:end], start, index)
    if final_states is not None:
        for state in states.values():
            state.open_questions = list(text_state.questions.values())
        final_states.update(states)
