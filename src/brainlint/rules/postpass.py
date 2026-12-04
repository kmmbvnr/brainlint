"""Resolve candidate findings after extraction, then evaluate windows and sections."""

from __future__ import annotations

import re
from itertools import groupby

from brainlint.canonical import match_key
from brainlint.models import Role, Signal


def _resolution(signal, step, later, decider):
    """Return the evidence sentences only when they cover the whole candidate."""
    pending = set(signal.concepts)
    evidence = []
    for other in later:
        e = other.extraction
        if signal.rule_id == "LOD001":
            if e.role not in (Role.EXAMPLE, Role.ANALOGY):
                break
            explained = set(e.concept_ids())
        elif signal.rule_id in ("REF001", "LOD003"):
            explained = {ref.concept for ref in e.introduced}
        elif signal.rule_id == "QUD001":
            refs = [r for r in step.extraction.introduced if r.concept in pending]
            if (
                (other.heading_question and decider.mentions(other.heading_question.text, refs))
                or any(decider.mentions(q.text, refs) for q in e.questions_opened)
                or (e.role == Role.OPEN_QUESTION and decider.mentions(other.sentence.text, refs))
            ):
                return [other.sentence.id]
            if e.role == Role.MOTIVATION and pending.intersection(e.concept_ids()):
                return [other.sentence.id]
            continue
        else:
            break
        if pending.intersection(explained):
            pending.difference_update(explained)
            evidence.append(other.sentence.id)
            if not pending:
                return evidence
    # A partial explanation leaves a LOD003 finding, but its quote must
    # identify one of the terms that still needs a definition.
    if signal.rule_id == "LOD003" and evidence and pending:
        signal.concepts = [c for c in signal.concepts if c in pending]
        if signal.object_id not in pending:
            ref = next(r for r in step.extraction.used if r.concept in pending)
            signal.object_id = ref.concept
            signal.quote = decider.terms.quote(ref, step.sentence.text)
    return []


def _demonstrated(refs, tokens):
    for ref in refs:
        if not ref.named:
            continue
        words = re.findall(r"\w+", ref.surface)
        if (
            words
            and (
                len(words) == 1
                or words[-1].lower()
                in {
                    "statement",
                    "keyword",
                    "branch",
                    "part",
                    "parts",
                    "function",
                    "call",
                    "operator",
                }
            )
            and words[0] in tokens
        ):
            return True
    return False


def _example_cue(steps, n):
    step = steps[n]
    if not step.fence_after or not re.search(
        r"(?:for example|for instance|например|вот пример)\s*[:.]?$", step.sentence.text, re.I
    ):
        return False
    for other in steps[max(0, n - 1) : n + 2]:
        if other.sentence.section == step.sentence.section and _demonstrated(
            [*other.extraction.introduced, *other.extraction.used], step.fence_after
        ):
            return True
    return False


def _sentence_findings(steps, config, decider):
    previous = {}
    for n, step in enumerate(steps):
        current = {}
        cue = _example_cue(steps, n)
        for reader in step.personas:
            d = reader.decision
            surviving = []
            for signal in d.candidates:
                if signal.rule_id == "RED001" and cue:
                    continue
                if signal.rule_id == "QUD001" and _demonstrated(
                    [r for r in step.extraction.introduced if r.concept in signal.concepts],
                    step.fence_before,
                ):
                    continue
                width = (
                    config.windows.example_sentences
                    if signal.rule_id == "LOD001"
                    else config.windows.late_resolution_sentences
                )
                related = _resolution(signal, step, steps[n + 1 : n + 1 + width], decider)
                prior = previous.get(reader.persona_id)
                if (
                    not related
                    and prior
                    and prior.rule_id == signal.rule_id
                    and signal.rule_id in ("LOD003", "REF001")
                    and set(signal.concepts).issubset(prior.concepts)
                ):
                    related = [steps[n - 1].sentence.id]
                    current[reader.persona_id] = prior
                if related:
                    d.withdrawn[signal.rule_id] = related
                else:
                    surviving.append(signal)
            d.signals = surviving[:1]
            d.also = [s.rule_id for s in surviving[1:]]
            if surviving:
                current[reader.persona_id] = surviving[0]
        previous = current


def _redundancy(section, config):
    if not config.rule("RED001").enabled:
        return
    for index, persona in enumerate(config.require_personas().personas):

        def below_floor(step, i=index, floor=persona.informativeness_floor):
            reader = step.personas[i]
            return reader.load < floor and not any(
                s.rule_id != "RED001" for s in reader.decision.signals
            )

        for low, group in groupby(section, key=below_floor):
            run = list(group)
            if not low or len(run) < config.windows.boring_run_sentences:
                continue
            first, last = run[0], run[-1]
            first.personas[index].decision.signals.append(
                Signal(
                    rule_id="RED001",
                    variant="window",
                    quote=first.sentence.text,
                    related=[s.sentence.id for s in run[1:]],
                    span=(first.sentence.span[0], last.sentence.span[1]),
                )
            )


def _emit(step, signal):
    for reader in step.personas:
        reader.decision.signals.append(signal)


_LATER_UNIT = re.compile(
    r"\b(?:later|coming|subsequent|future|next|following) (?:chapters?|sections?|lessons?)\b"
    r"|\b(?:следующ|дальнейш|последующ|будущ)\w* (?:глав|раздел|урок)\w*\b",
    re.I,
)
_PREVIEW = re.compile(
    r"\b(?:see|look at|return to|cover|discuss|examin|compar|explor|consider|show|give|learn|"
    r"увид|рассмотр|разбер|обсуд|сравн|покаж|верн|привед|привод)\w*\b",
    re.I,
)
_EXAMPLES = re.compile(
    r"\b(?:other|else|additional|further examples|not the only|"
    r"друг\w*|ещ[её]|не единственн\w*|дополнительн\w*)\b",
    re.I,
)
_WHICH = re.compile(r"^(?:which|what|where|каки\w*|како\w*|где)\b", re.I)
_LOCAL = re.compile(
    r"\b(?:here|now|this (?:section|exercise|chapter)|before continuing|"
    r"сейчас|здесь|в эт(?:ой|ом) (?:главе|разделе|упражнении))\b",
    re.I,
)
_FUNCTION_WORDS = set(
    match_key(
        "what which where other else examples example are is do does can also of in "
        "какие каких какой где другие ещё еще примеры также из в"
    ).split()
)


def _subject_words(text):
    return [w for w in match_key(text).split() if w not in _FUNCTION_WORDS]


def _in_order(words, text):
    remaining = iter(match_key(text).split())
    return all(w in remaining for w in words)


def _deferred_example(question, step, section):
    """Only waive the local answer when the preview identifies this specific curiosity."""
    if not _WHICH.match(question) or not _EXAMPLES.search(question):
        return False
    words = _subject_words(question)
    if not words or _LOCAL.search(question):
        return False
    source = step.sentence.text
    if not _LATER_UNIT.search(source):
        return False
    # Keep independent clauses separate: a later reference can concern a different topic.
    clauses = re.split(
        r"[;!?]|\b(?:but|whereas|while|however|но|однако|тогда как)\b|,\s+(?:а|and|и)\s+",
        source,
        flags=re.I,
    )
    if not any(
        _LATER_UNIT.search(c)
        and not _LOCAL.search(c)
        and (verb := _PREVIEW.search(c))
        and _EXAMPLES.search(c[verb.end() :])
        and _in_order(words, c[verb.end() :])
        and not re.search(r"\b(?:won't|will not|не (?:будем|рассмотрим|увидим))\b", c, re.I)
        for c in clauses
    ):
        return False
    # A local instruction or an extracted premise can still require the answer.
    return not any(
        (
            s is not step
            and s.extraction.role == Role.INSTRUCTION
            and _in_order(words, s.sentence.text)
        )
        or any(
            not p.stated_in_text and _in_order(words, p.proposition)
            for p in s.extraction.prerequisites
        )
        for s in section
    )


def finalize(steps, config, decider):
    opened = {}  # question ID -> (text, first prose anchor, section)
    threshold = config.rule("QUD003").params["max_open_questions"]

    def open_question(step, qid, text, initial_count):
        before = len(opened)
        opened[qid] = (text, step, step.sentence.section)
        if config.rule("QUD003").enabled and max(initial_count, before) <= threshold < len(opened):
            earlier, anchor, _ = next(iter(opened.values()))
            _emit(
                step,
                Signal(
                    rule_id="QUD003",
                    quote=text,
                    detail=earlier,
                    count=len(opened),
                    related=[anchor.sentence.id],
                ),
            )

    _sentence_findings(steps, config, decider)
    for _, group in groupby(steps, key=lambda s: s.sentence.section):
        section = list(group)
        deferred = set()
        _redundancy(section, config)
        for step in section:
            e = step.extraction

            if step.heading_question:
                open_question(
                    step, step.heading_question.id, step.heading_question.text, len(opened)
                )
            initial_count = len(opened)
            for qid in e.questions_closed:
                opened.pop(qid, None)
            for q in e.questions_opened:
                if q.bibliography_span:
                    continue
                quote = q.text if q.text in step.sentence.text else step.sentence.text
                open_question(step, q.id, quote, initial_count)
                if _deferred_example(q.text, step, section):
                    deferred.add(q.id)
        if config.rule("QUD002").enabled and len(section) >= config.windows.min_section_sentences:
            for qid, (text, anchor, origin) in opened.items():
                if origin == section[0].sentence.section and qid not in deferred:
                    _emit(
                        anchor,
                        Signal(rule_id="QUD002", quote=text, related=[section[-1].sentence.id]),
                    )
