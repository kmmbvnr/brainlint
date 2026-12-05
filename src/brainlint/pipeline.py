"""Run sentences through the layers, one at a time, in reading order."""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from brainlint.backends import Decider, EarlierPremise, ExtractionContext, Extractor
from brainlint.canonical import match_key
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


def _grounded_observation(given, target, context):
    """Resolve a short observed property against its immediately preceding referent."""
    if len(context.read_so_far) < 2:
        return False
    observed = re.fullmatch(
        r"the (?P<feature>\w+) (?P<prep>on|in|of) the (?P<object>\w+) "
        r"(?P<predicate>(?:is|was) [\w -]+)[.!]?",
        given,
    )
    if not observed:
        return False
    feature, prep, owner, predicate = observed.groups()
    # One observed object's property can ground a decision about that object.
    # It does not establish a general rule about the entire population.
    if not re.search(rf"\b(?:(?:this|that|the) {owner}|it)\b", target):
        return False
    introduction, observation = context.read_so_far[-2:]
    if observation.text.casefold().strip(" .!") != f"the {feature} {predicate}":
        return False
    attachment = rf"\bthe {feature} {prep} the (?:\w+ of the )?{owner}\b"
    instruction = introduction.text.strip(" .!")
    attention = r"(?:look at|inspect|examine|check|observe|locate|find) "
    if re.fullmatch(attention + attachment, instruction, re.I):
        return True
    # A local claim can resolve "the front" to "the front of the envelope".
    # Require the short source relation and an independently mentioned owner.
    relation = re.fullmatch(attention + rf"the {feature} {prep} the (\w+)", instruction, re.I)
    if not relation or not any(
        re.search(rf"\b{owner}\b", sentence.text, re.I) for sentence in context.read_so_far[-3:-2]
    ):
        return False
    expanded = rf"\bthe {feature} {prep} the {re.escape(relation[1])} of the {owner}\b"
    return any(re.search(expanded, claim, re.I) for claim in context.claims[-2:])


def _supported_premise(pre, sentence, extraction, context):
    if pre.stated_in_text:
        return True
    if pre.target is not None or pre.given is not None:
        target = (pre.target or "").strip().casefold()
        given = (pre.given or "").strip().casefold()
        if not target or not given or given == target or target not in sentence.text.casefold():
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
        return any(given in source.casefold() for source in sources) or _grounded_observation(
            given, target, context
        )
    # Older recordings lack the two evidence fields. A signpost with a topic gloss
    # supplies no inferential link. A transition can still draw a conclusion.
    gloss = re.search(
        r"\b(?:is (?:an? |the )?(?:field|discipline|branch|name|term)|"
        r"means|называется|область знаний|раздел науки)\b",
        pre.proposition,
        re.I,
    )
    inference = re.search(
        r"\b(?:therefore|because|thus|hence|so|следовательно|поэтому|поскольку)\b",
        sentence.text,
        re.I,
    )
    return not (gloss and extraction.role == Role.TRANSITION and not inference)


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
    questions = [
        " " + match_key(q.text) + " "
        for q in context.open_questions
        if q.id in extraction.questions_closed
    ]

    # Legacy observations may have no concept annotations. Require a textual
    # link as well as the question closure, allowing inflection in the quotation.
    def stems(text):
        return {
            w[:4]
            for w in match_key(text).split()
            if len(w) >= 4
            and w not in {"with", "that", "this", "from", "then", "when", "which", "есть", "этот"}
        }

    cited = bool(stems(given) & stems(pre.proposition))
    explicit_outcomes = set()
    question_outcomes = set()
    for ref in extraction.used:
        if (
            not ref.span
            or ref.surface.casefold() not in pre.target.casefold()
            or ref.concept == pre.concept
            or ref.concept in observed_ids
        ):
            continue
        names = terms.term_names.get(ref.concept, ())
        # Either the observation names the given concept and the premise names
        # the inferred outcome, or an earlier question explicitly asks about
        # that outcome and the premise relates it back to the observation.
        adjacent = pre.concept in observed_ids and any(" " + n + " " in proposition for n in names)
        asked = cited and any(
            " " + n + " " in question
            and any(len(w) > 3 and " " + w + " " in proposition for w in n.split())
            for n in names
            for question in questions
        )
        if adjacent:
            explicit_outcomes.add(ref.concept)
        elif asked:
            question_outcomes.add(ref.concept)
    outcomes = explicit_outcomes or question_outcomes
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
    if pre.stated_in_text or not pre.target or not pre.given:
        return None
    task = sentence.text.strip()
    parts = re.split(r"[;:—]", task)
    introduction, instruction = " ".join(parts[:-1]), parts[-1]
    match = re.match(
        r"^(?:record|enter|write|fill|calculate|compute|determine|"
        r"запишите|введите|заполните|вычислите|определите)\b\s*(.+)",
        instruction.strip(),
        re.I,
    )
    if not match or pre.target.casefold() not in task.casefold():
        return None
    rest = match_key(match[1])
    result = None
    # A task quoted as its own evidence cannot prove a formula. Independently
    # check that its direct object actually names the configured result.
    if pre.given == pre.target == task:
        label = vocabulary.get(pre.concept)
        if not label:
            return None
        for name in (label.label, *label.aliases):
            words = match_key(name).split()
            if not words:
                continue
            forms = [" ".join(words)]
            # "blue seal catalog mark" can be requested as "catalog mark for blue seal".
            forms.extend(" ".join([*words[i:], "for", *words[:i]]) for i in range(1, len(words)))
            if any(rest == form or rest.startswith(form + " ") for form in forms):
                result = (pre.concept, name)
                break
        if result is None and introduction:
            # Two named choices precede an instruction that only repeats their
            # shared field and owner. Knowing both conventions cannot select one.
            requested = set(rest.split())
            listed = set(match_key(introduction).split())
            choices = []
            for concept in vocabulary.values():
                words = set(match_key(concept.label).split())
                omitted = words - requested
                if omitted and omitted <= listed and words & requested:
                    choices.append((words & requested, omitted, concept.label))
            if len(choices) == 2:
                (shared, first, left), (other, second, right) = choices
                if len(shared) >= 2 and shared == other and first.isdisjoint(second):
                    question = (
                        f"Какой результат здесь нужен: «{left}» или «{right}»?"
                        if context.language == "ru"
                        else f"Which result is requested here: “{left}” or “{right}”?"
                    )
                    return TaskMapping(
                        **pre.model_dump(exclude={"proposition"}),
                        proposition=question,
                        ambiguous_result=True,
                    )
    elif _supported_premise(pre, sentence, extraction, context):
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


def locate(text: str, span: Span, surface: str) -> Span | None:
    """Offsets of ``surface`` inside ``text[span]``, ignoring case and line breaks."""
    words = surface.split()
    if not text or not words:
        return None
    pattern = r"\s+".join(map(re.escape, words))
    match = re.compile(pattern, re.IGNORECASE).search(text, span[0], span[1])
    return (match.start(), match.end()) if match else None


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
    body = re.sub(r"\b(?:jam|stick)s?\b", "jam", body)
    return ("cause", match_key(body))


def _wrong_named_entity(question, answer):
    asks_fault = re.search(
        r"\b(?:name of (?:the |this )?(?:problem|fault)|"
        r"(?:fault|problem) (?:called|named))\b",
        question,
        re.I,
    )
    names_remedy = re.search(r"\b(?:procedure|remedy|method|approach|technique)\b", answer, re.I)
    names_fault = re.search(
        r"\b(?:calls? (?:the |this )?(?:fault|problem)|"
        r"(?:fault|problem) (?:is |was )?(?:called|named))\b",
        answer,
        re.I,
    )
    return asks_fault and names_remedy and not names_fault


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
    relation = _CONDITION_LINK.search(answer)
    if not (_OBSERVATION.search(answer) and relation):
        return False
    # Match the requested condition after the question stem. Short anaphoric
    # questions have no explicit condition; the extractor supplies their referent.
    stop = {"that", "there", "still", "this", "whether", "what", "from", "что", "этот"}
    condition = {
        w for w in match_key(question.text[request.end() :]).split() if len(w) > 2 and w not in stop
    }
    # The carrier of an indicator may be unrelated to what it indicates.
    # Compare the condition clause with the request, excluding the carrier.
    indicated = answer[relation.end() :]
    if relation.group().lower() in {"when", "if", "когда", "если"}:
        indicated = indicated.split(",", 1)[0]
    observed_words = {w.removesuffix("ed") for w in match_key(indicated).split()}
    return all(w.removesuffix("ed") in observed_words for w in condition)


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
        if (
            pending
            and heading_id not in extraction.questions_closed
            and _answers_why_heading(pending, sentence, extraction, concepts_by_id)
        ):
            extraction = extraction.model_copy(
                update={"questions_closed": [*extraction.questions_closed, heading_id]}
            )
        for qid in extraction.questions_closed:
            legacy_questions.pop(qid, None)
        links = []
        for question in extraction.questions_opened:
            legacy_questions[question.id] = OpenQuestion(
                id=question.id, text=question.text, opened_at=sentence.id
            )
            if (
                pending
                and not question.bibliography_span
                and _question_key(pending.text) == _question_key(question.text)
            ):
                group = equivalents.setdefault(heading_id, {heading_id})
                group.add(question.id)
                equivalents[question.id] = group
                links.append(
                    {
                        "kind": "equivalent_question",
                        "heading": heading_id,
                        "heading_line": heading_lines.get(sentence.section),
                        "heading_text": pending.text,
                        "question": question.id,
                        "source": question.text,
                        "sentence": sentence.id,
                        "line": index.position(sentence.span[0])[0],
                    }
                )
        closed = []
        for qid in extraction.questions_closed:
            question = text_state.questions.get(qid)
            if (
                not question
                or _wrong_named_entity(question.text, sentence.text)
                or not _answers_requested_question(question, sentence)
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
        prepare_predicates = getattr(decider, "prepare_predicates", None)
        if prepare_predicates is not None:
            prepare_predicates(
                sentence,
                extraction,
                personas.personas,
                states,
                previous=None if section_start or code else previous_step,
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
            if profile_priors is None:
                advance(state, persona, sentence, extraction, end_time, number)
            else:
                state.learn(
                    persona,
                    sentence,
                    extraction,
                    end_time,
                    number,
                    index.position(sentence.span[0])[0],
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
