"""Run sentences through the layers, one at a time, in reading order."""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from brainlint.backends import Decider, EarlierPremise, ExtractionContext, Extractor
from brainlint.canonical import match_key, reverses_source_order
from brainlint.config import MemoryParameters, load_defaults
from brainlint.diagnostics import LineIndex
from brainlint.models import (
    Decision,
    Extraction,
    Finding,
    ObservationBridge,
    OpenQuestion,
    PersonaSet,
    ReaderState,
    Role,
    Section,
    Sentence,
    Span,
    TaskMapping,
)
from brainlint.profile_priors import ProfileReader
from brainlint.reader import advance, prepare, word_count
from brainlint.terms import TermEvidence


def _supported_premise(pre, sentence, extraction, context):
    if pre.stated_in_text:
        return True
    if pre.target is not None or pre.given is not None:
        target = (pre.target or "").strip().casefold()
        given = (pre.given or "").strip().casefold()
        if not target or not given or given == target or target not in sentence.text.casefold():
            return False
        if given.strip(" .") == pre.proposition.strip(" .").casefold():
            # Repeating the supplied fact cannot explain its application to a new conclusion.
            return False
        # An explanation can introduce a relation and assert it in other words.
        # Requiring that same assertion as a premise would create a circular gap.
        if (
            extraction.role in (Role.MECHANISM, Role.DEFINITION, Role.CLAIM)
            and target.rstrip(" .") == sentence.text.casefold().strip(" .")
            and any(r.concept == pre.concept and r.span for r in extraction.introduced)
            and pre.proposition.strip(" .").casefold()
            in {claim.strip(" .").casefold() for claim in extraction.claims}
        ):
            return False
        sources = [sentence.text, *context.claims, *(s.text for s in context.read_so_far)]
        return any(given in source.casefold() for source in sources)
    # A legacy observation supplies no source spans for a signpost's alleged inference.
    return extraction.role != Role.TRANSITION


def _observation_bridge(pre, extraction, previous, context, terms):
    if (
        pre.stated_in_text
        or not pre.target
        or not pre.given
        or extraction.role not in (Role.CLAIM, Role.MECHANISM)
    ):
        return pre
    given = pre.given.strip().casefold()
    if not any(given in s.text.casefold() for s in context.read_so_far):
        return pre
    proposition = " " + match_key(pre.proposition) + " "
    observed_ids = set()
    if previous and given in previous[0].text.casefold():
        observed_ids = set(previous[1].concept_ids())
    closed_questions = [q for q in context.open_questions if q.id in extraction.questions_closed]
    outcomes = {
        ref.concept
        for ref in extraction.used
        if ref.span
        and ref.surface.casefold() in pre.target.casefold()
        and ref.concept not in observed_ids
        and (
            (
                pre.concept in observed_ids
                and any(
                    " " + name + " " in proposition
                    for name in terms.term_names.get(ref.concept, ())
                )
            )
            or any(ref.surface.casefold() in q.text.casefold() for q in closed_questions)
        )
    }
    if len(outcomes) != 1:
        return pre
    outcome = next(iter(outcomes))
    stated = pre.proposition.strip(" .").casefold() in {
        c.strip(" .").casefold() for c in context.claims
    }
    return ObservationBridge(
        **(
            pre.model_dump()
            | {"concept": outcome, "observation_concept": pre.concept, "stated_in_text": stated}
        )
    )


def _task_mapping(extraction, sentence, context, vocabulary):
    """Ground the requested output separately from the extractor's proposed formula."""
    if extraction.role != Role.INSTRUCTION or len(extraction.prerequisites) != 1:
        return None
    pre = extraction.prerequisites[0]
    if pre.stated_in_text or not pre.target:
        return None
    if len(pre.candidate_outputs) >= 2:
        if pre.target.strip().casefold() not in sentence.text.casefold():
            return None
        grounded_used = {r.concept for r in extraction.used if r.named and r.span}
        candidates = list(dict.fromkeys(pre.candidate_outputs))
        if len(candidates) >= 2 and all(
            cid in vocabulary and cid in grounded_used for cid in candidates
        ):
            names = [vocabulary[cid].label or cid for cid in candidates]
            if context.language == "ru":
                joined = ", ".join(f"«{n}»" for n in names[:-1]) + f" или «{names[-1]}»"
                question = f"Какой результат нужен здесь: {joined}?"
            else:
                joined = ", ".join(f"“{n}”" for n in names[:-1]) + f" or “{names[-1]}”"
                question = f"Which output applies here: {joined}?"
            return TaskMapping(
                **(
                    pre.model_dump()
                    | {
                        "concept": candidates[0],
                        "proposition": question,
                        "candidate_outputs": candidates,
                    }
                )
            )
        return None
    if not pre.given:
        return None
    if not _supported_premise(pre, sentence, extraction, context):
        return None
    # A requested result must be identified by a grounded reference, separately
    # from the premises or the extractor's proposed operation.
    task = sentence.text.strip()
    result = None
    refs = [r for r in extraction.used if r.named and r.span]
    if len(refs) == 1 and pre.concept not in extraction.concept_ids():
        ref = refs[0]
        label = vocabulary.get(ref.concept)
        if (
            label
            and ref.surface.casefold() in pre.target.casefold()
            and pre.given.casefold() not in task.casefold()
            and match_key(ref.surface) in {match_key(n) for n in (label.label, *label.aliases)}
        ):
            result = (ref.concept, ref.surface)
    if not result:
        return None
    cid, name = result
    claim = pre.proposition.strip().rstrip(".").casefold()
    # An exact claim about a neighboring output is still not a rule for this task.
    words = set(match_key(claim).split())
    if not set(match_key(name).split()) <= words or any(
        concept.id != cid and concept.label and set(match_key(concept.label).split()) <= words
        for concept in vocabulary.values()
    ):
        claim = ""
    if claim and any(claim == s.text.strip().rstrip(".").casefold() for s in context.read_so_far):
        return pre.model_copy(update={"concept": cid, "stated_in_text": True})
    question = (
        f"По какому правилу здесь определить «{name}»?"
        if context.language == "ru"
        else f"Which rule determines “{name}” for this task?"
    )
    return TaskMapping(
        **(pre.model_dump() | {"concept": cid, "proposition": question, "candidate_claim": claim})
    )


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
    fence_before: frozenset[str] = frozenset()
    fence_after: frozenset[str] = frozenset()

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

    prior_premises: list[EarlierPremise] = field(default_factory=list)

    def advance(self, sentence: Sentence, extraction: Extraction) -> None:
        repaired = {(r.earlier, r.premise) for r in extraction.repairs or ()}
        asserted = {c.strip(" .").casefold() for c in extraction.claims}
        self.prior_premises = [
            p
            for p in self.prior_premises
            if (p.sentence.id, p.proposition) not in repaired
            and p.proposition.strip(" .").casefold() not in asserted
        ]
        self.prior_premises.extend(
            EarlierPremise(sentence, p.proposition)
            for p in extraction.prerequisites
            if not isinstance(p, TaskMapping) and not p.stated_in_text and p.proposition
        )
        # Bound the extra context without evicting the reader's actual gap history.
        self.prior_premises = self.prior_premises[-8:]
        self.read.append(sentence)
        self.claims.extend(extraction.claims)
        for concept_id in extraction.concept_ids():
            self.concepts.setdefault(concept_id)
        for question_id in extraction.questions_closed:
            self.questions.pop(question_id, None)
        for question in extraction.questions_opened:
            self.questions[question.id] = OpenQuestion(
                id=question.id,
                text=question.text,
                opened_at=sentence.id,
                bibliography_span=question.bibliography_span,
            )


def locate(text: str, span: Span, surface: str, *, whole: bool = False) -> Span | None:
    """Offsets of ``surface`` inside ``text[span]``, ignoring case and line breaks."""
    words = surface.split()
    if not text or not words:
        return None
    pattern = r"\s+".join(map(re.escape, words))
    if whole:
        pattern = rf"(?<!\w){pattern}(?!\w)"
    match = re.compile(pattern, re.IGNORECASE).search(text, span[0], span[1])
    return (match.start(), match.end()) if match else None


def _named_uses(extraction, text, sentence):
    """First grounded name per concept, excluding substrings of other words."""
    names = {}
    for ref in extraction.used:
        if ref.concept in names or not ref.named or not ref.span:
            continue
        span = locate(text, sentence.span, ref.surface, whole=True)
        if span:
            names[ref.concept] = ref.model_copy(update={"span": span})
    return names


def _bibliography_span(text, span, question):
    # A sentence can cross numbered entries. Match the entire title field
    # on its own source line; a question in an adjacent note remains prose.
    left, right = span
    start = text.find(question, left, right)
    if start < 0 or text.find(question, start + 1, right) >= 0:
        return None
    end = start + len(question)
    line_start = text.rfind("\n", 0, start) + 1
    prefix = text[line_start:start]
    if not re.match(r"^\s*\[\d+\]\s+", prefix):
        return None
    suffix = text[end:].split("\n", 1)[0]
    linked = re.fullmatch(r"\s*\[\d+\]\s+(?:[^\[\]]+\.\s+)?\[", prefix) and re.match(
        r"^\]\(https?://[^\s)]+\)", suffix
    )
    listed = re.fullmatch(r"\s*\[\d+\]\s+", prefix) and re.match(r"^\s+[—–-]\s+https?://", suffix)
    return (start, end) if linked or listed else None


def _with_spans(extraction: Extraction, text: str, span: Span) -> Extraction:
    def place(refs):
        return [r.model_copy(update={"span": locate(text, span, r.surface)}) for r in refs]

    return extraction.model_copy(
        update={
            "introduced": place(extraction.introduced),
            "used": place(extraction.used),
            "questions_opened": [
                q.model_copy(update={"bibliography_span": _bibliography_span(text, span, q.text)})
                for q in extraction.questions_opened
            ],
        }
    )


def _question_key(text):
    # Normalize interrogative word order while preserving participants, predicate
    # order, negation and qualifiers. Topic overlap alone cannot establish identity.
    phrase = text.casefold().strip().rstrip("?").replace("’", "'")
    causal = re.match(r"^(?:why|what (?:makes|causes)|почему|отчего)\s+", phrase)
    if not causal:
        return ("literal", phrase)
    body = phrase[causal.end() :]
    # Invert a simple contracted auxiliary and noun phrase only. Never
    # move negation across another predicate (expect failure vs not expect).
    body = re.sub(r"^(do|does|did)n't ((?:the |a |an )?\w+) ", r"\2 not ", body)
    body = re.sub(r"\b(?:do|does|did)n't\b", "not", body)
    body = re.sub(r"^(?:do|does|did)\s+", "", body)
    return ("cause", match_key(body))


def _grounded_answer(question, extraction, sentence_text="", code=()):
    if extraction.answers is not None:
        if extraction.role in (Role.OPEN_QUESTION, Role.FILLER, Role.TRANSITION):
            return False
        for item in extraction.answers:
            evidence = item.evidence.strip()
            if (
                item.question_id == question.id
                and evidence
                and (evidence in sentence_text or any(evidence in block for block in code))
                and not reverses_source_order(question.text, evidence)
            ):
                return True
        return False
    refs = [ref for ref in (*extraction.used, *extraction.introduced) if ref.named and ref.span]
    question_order = []
    for ref in sorted(refs, key=lambda r: r.span):
        words = match_key(ref.surface)
        where = (" " + match_key(question.text) + " ").find(" " + words + " ")
        if words and where >= 0:
            question_order.append(where)
    if question_order != sorted(question_order):
        return False
    # The claimed answer must have support beyond a bare closure id. Require
    # a source-bound topic or a quoted observation and conclusion.
    return bool(question_order) or any(
        p.target and p.given and p.target != p.given for p in extraction.prerequisites
    )


def _fence_tokens(text):
    lines = text.strip().splitlines()
    if len(lines) < 2 or not re.match(r"^[`~]{3,}", lines[0]):
        return frozenset()
    code = "\n".join(lines[1:])
    # A keyword mentioned only in a printed string or comment is not demonstrated.
    code = re.sub(r""" "[^"\n]*" | '[^'\n]*' | \# [^\n]* | // [^\n]* """, " ", code, flags=re.X)
    return frozenset(re.findall(r"\b\w+\b", code))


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
    profile_priors=None,
    final_states: dict[str, ReaderState] | None = None,
) -> Iterator[SentenceStep]:
    """Score each sentence against the preceding reader state, then apply its evidence."""
    vocabulary = tuple(personas.vocabulary())
    terms = TermEvidence(vocabulary)
    concepts_by_id = {c.id: c for c in vocabulary}
    watch_list = tuple(personas.misconceptions())
    index = LineIndex(text)
    heading_lines = {s.id: index.position(s.span[0])[0] for s in sections if s.span}
    titles = {s.id: s.title for s in sections}
    text_state = _TextState()
    legacy_questions = {}
    equivalents = {}
    reader_type = ProfileReader if profile_priors is not None else ReaderState
    states = {p.id: reader_type.from_persona(p) for p in personas.personas}
    if profile_priors and profile_priors.arm == "B":
        for persona in personas.personas:
            states[persona.id].ordinary = ReaderState.from_persona(persona)
    previous_end = 0
    previous_section: int | None = None
    memory = memory or MemoryParameters.model_validate(load_defaults()["memory"])
    rate = memory.reading_rate_wpm_en if language == "en" else memory.reading_rate_wpm_ru
    block_starts = [start for start, _ in code_blocks]
    fence_tokens = [_fence_tokens(text[a:b]) for a, b in code_blocks]
    previous_step = None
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
                legacy_questions[qid] = heading_question
        seconds += 60 * sum(word_count(block) for block in code) / rate
        end_time = seconds + 60 * word_count(sentence.text) / rate
        context = ExtractionContext(
            language=language,
            read_so_far=tuple(text_state.read),
            prior_premises=tuple(text_state.prior_premises),
            known_concepts=tuple(text_state.concepts),
            open_questions=tuple(text_state.questions.values()),
            legacy_questions=tuple(legacy_questions.values())
            if legacy_questions != text_state.questions
            else None,
            vocabulary=vocabulary,
            misconceptions=watch_list,
            heading=titles.get(sentence.section),
            section_start=sentence.section != previous_section and sentence.section != 0,
            code=code,
            claims=tuple(text_state.claims),
        )
        extraction = _with_spans(extractor.extract(sentence, context), text, sentence.span)
        mapping = _task_mapping(extraction, sentence, context, concepts_by_id)
        supported = (
            [mapping]
            if mapping
            else [
                _observation_bridge(
                    p, extraction, None if section_start else previous_step, context, terms
                )
                for p in extraction.prerequisites
                if _supported_premise(p, sentence, extraction, context)
            ]
        )
        if supported != extraction.prerequisites:
            extraction = extraction.model_copy(update={"prerequisites": supported})
        heading_id = f"heading-{sentence.section}"
        pending = text_state.questions.get(heading_id)
        for qid in extraction.questions_closed:
            legacy_questions.pop(qid, None)
        links = []
        for question in extraction.questions_opened:
            legacy_questions[question.id] = OpenQuestion(
                id=question.id, text=question.text, opened_at=sentence.id
            )
            target_id = None
            target_q = None
            if (
                pending
                and not question.bibliography_span
                and _question_key(pending.text) == _question_key(question.text)
            ):
                target_id, target_q = heading_id, pending
            elif (
                question.equivalent_to
                and not question.bibliography_span
                and (existing := text_state.questions.get(question.equivalent_to)) is not None
                and not existing.bibliography_span
                and not reverses_source_order(existing.text, question.text)
            ):
                target_id, target_q = question.equivalent_to, existing
            if target_id is not None and target_q is not None:
                group = equivalents.setdefault(target_id, {target_id})
                group.add(question.id)
                equivalents[question.id] = group
                link = {
                    "kind": "equivalent_question",
                    "heading": target_id,
                    "heading_text": target_q.text,
                    "question": question.id,
                    "source": question.text,
                    "sentence": sentence.id,
                    "line": index.position(sentence.span[0])[0],
                }
                if target_id == heading_id:
                    link["heading_line"] = heading_lines.get(sentence.section)
                links.append(link)
        closed = []
        candidate_closures = list(
            dict.fromkeys(
                [
                    *extraction.questions_closed,
                    *(a.question_id for a in extraction.answers or ()),
                ]
            )
        )
        for qid in candidate_closures:
            question = text_state.questions.get(qid)
            if not question or not _grounded_answer(
                question, extraction, sentence.text, context.code
            ):
                continue
            closed.append(qid)
            for other in sorted(equivalents.get(qid, ())):
                if other != qid and other in text_state.questions and other not in closed:
                    closed.append(other)
                    links.append(
                        {
                            "kind": "equivalent_answer",
                            "question": qid,
                            "equivalent": other,
                            "sentence": sentence.id,
                            "source": sentence.text,
                            "line": index.position(sentence.span[0])[0],
                        }
                    )
        if closed != extraction.questions_closed:
            extraction = extraction.model_copy(
                update={"questions_closed": list(dict.fromkeys(closed))}
            )
        steps = []
        names = _named_uses(extraction, text, sentence)
        for persona in personas.personas:
            state = states[persona.id]
            state.open_questions = [q for q in context.open_questions if not q.bibliography_span]
            if section_start:
                state.previous_role = None
                state.unmotivated_run = False
            if profile_priors is not None:
                state.observe_priors(
                    profile_priors,
                    persona,
                    language,
                    extraction,
                    sentence,
                    index.position(sentence.span[0])[0],
                    previous_claims,
                )
            prepare(state, extraction, seconds, number, memory)
        prepare_step = getattr(decider, "prepare_step", None)
        if prepare_step is not None:
            prepare_step(sentence, context)
        prepare_predicates = getattr(decider, "prepare_predicates", None)
        if prepare_predicates is not None:
            prepare_predicates(sentence, extraction, personas.personas, states)
        decide_batch = getattr(decider, "decide_batch", None)
        batch_decisions = (
            decide_batch(sentence, extraction, personas.personas, states)
            if decide_batch is not None and len(personas.personas) > 1
            else None
        )
        for persona in personas.personas:
            state = states[persona.id]
            load = len(terms.loaded_refs(sentence, extraction, state))
            reading_events = ()
            if histories:
                history = histories[persona.id]
                start = len(history.events)
                history.events.extend(links)
                for question in extraction.questions_opened:
                    if question.bibliography_span:
                        a, b = question.bibliography_span
                        history.events.append(
                            {
                                "kind": "bibliographic_mention",
                                "question": question.id,
                                "source": text[a:b],
                                "start": a,
                                "end": b,
                                "sentence": sentence.id,
                                "line": index.position(a)[0],
                            }
                        )
                history.observe(sentence, extraction, state, index, text, previous_claims)
            reactivated = tuple(
                cid
                for cid in extraction.concept_ids()
                if cid in state.concepts and state.concepts[cid].cold and state.concepts[cid].taught
            )
            decision = (
                batch_decisions[persona.id]
                if batch_decisions is not None
                else decider.decide(sentence, extraction, persona, state)
            )
            if experiments:
                experiments[persona.id].observe(
                    sentence, extraction, state, index.position(sentence.span[0])[0]
                )
            if profile_priors is None:
                exposures = advance(state, persona, sentence, extraction, end_time, number, names)
            else:
                exposures = state.learn(
                    persona,
                    sentence,
                    extraction,
                    end_time,
                    number,
                    index.position(sentence.span[0])[0],
                    names,
                )
            if histories:
                for ref in exposures:
                    a, b = ref.span
                    history.events.append(
                        {
                            "kind": "named_exposure",
                            "concept": ref.concept,
                            "sentence": sentence.id,
                            "line": index.position(a)[0],
                            "start": a,
                            "end": b,
                            "source": text[a:b],
                            "end_seconds": end_time,
                        }
                    )
                reading_events = tuple(history.events[start:])
            steps.append(
                PersonaStep(
                    persona_id=persona.id,
                    load=load,
                    load_ceiling=persona.load_ceiling,
                    decision=decision,
                    reactivated=reactivated,
                    reading_events=reading_events,
                )
            )
        for claim in extraction.claims:
            previous_claims[claim.strip(" .").casefold()] = sentence
        previous_step = (sentence, extraction)
        seconds = end_time
        text_state.advance(sentence, extraction)
        previous_end, previous_section = sentence.span[1], sentence.section
        pos = bisect_left(block_starts, sentence.span[1])
        before = after = frozenset()
        if pos and not text[code_blocks[pos - 1][1] : sentence.span[0]].strip():
            before = fence_tokens[pos - 1]
        if pos < len(code_blocks) and not text[sentence.span[1] : block_starts[pos]].strip():
            after = fence_tokens[pos]
        yield SentenceStep(sentence, extraction, tuple(steps), heading_question, before, after)
    if histories:
        for start, end in code_blocks:
            if start >= previous_end and not text[previous_end:start].strip():
                for history in histories.values():
                    history.fence(text[start:end], start, index)
    if final_states is not None:
        for state in states.values():
            state.open_questions = [
                q for q in text_state.questions.values() if not q.bibliography_span
            ]
        final_states.update(states)
