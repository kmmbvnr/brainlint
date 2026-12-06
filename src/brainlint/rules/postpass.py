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
        if ref.surface.strip("`") in tokens:
            return True
        cid = ref.concept.removeprefix("new:")
        if (
            len(cid) >= 2
            and cid in tokens
            and re.search(rf"(?<!\w){re.escape(cid)}(?!\w)", ref.surface, re.I)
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
    definitions = {}
    for n, step in enumerate(steps):
        if n and step.sentence.section != steps[n - 1].sentence.section:
            definitions.clear()
        current = {}
        cue = _example_cue(steps, n)
        for reader in step.personas:
            d = reader.decision
            surviving = []
            reported = definitions.setdefault(reader.persona_id, {})
            for ref in step.extraction.introduced:
                reported.pop(ref.concept, None)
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
                if not related and signal.rule_id == "LOD003":
                    fresh = [c for c in signal.concepts if c not in reported]
                    if not fresh:
                        related = list(dict.fromkeys(reported[c] for c in signal.concepts))
                    elif signal.object_id not in fresh:
                        ref = next(r for r in step.extraction.used if r.concept in fresh)
                        signal.object_id = ref.concept
                        signal.quote = decider.terms.quote(ref, step.sentence.text)
                    signal.concepts = fresh or signal.concepts
                prior = previous.get(reader.persona_id)
                if (
                    not related
                    and prior
                    and prior.rule_id == signal.rule_id
                    and signal.rule_id == "REF001"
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
                if surviving[0].rule_id == "LOD003":
                    reported[surviving[0].object_id] = step.sentence.id
        previous = current


def _given_sources(steps):
    """Earlier source locations for a prerequisite whose target is in the current sentence."""
    sources = []
    protected = set()
    for step in steps:
        current = step.sentence.text.casefold()
        for premise in step.extraction.prerequisites:
            given = (premise.given or "").strip().casefold()
            target = (premise.target or "").strip().casefold()
            if not given or not target or given == target or target not in current:
                continue
            protected.update(start for start, text in sources if given in text)
        sources.append((step.sentence.span[0], current))
    return protected


def _redundancy(section, config, given_sources):
    if not config.rule("RED001").enabled:
        return
    for index, persona in enumerate(config.require_personas().personas):

        def below_floor(step, i=index, floor=persona.informativeness_floor):
            # A cell can supply the key or value another cell needs.
            if step.sentence.protected_table_entry:
                return False
            reader = step.personas[i]
            return reader.load < floor and not any(
                s.rule_id != "RED001" for s in reader.decision.signals
            )

        for low, group in groupby(section, key=below_floor):
            run = list(group)
            if not low or len(run) < config.windows.boring_run_sentences:
                continue
            # A familiar sequence can still pose the question the passage answers,
            # or supply the only quoted observation behind a subsequent inference.
            if any(s.extraction.questions_opened or s.extraction.questions_closed for s in run):
                continue
            first, last = run[0], run[-1]
            # Another occurrence of the same words can be a question or a quotation.
            # It does not establish that this observation is dispensable.
            if any(step.sentence.span[0] in given_sources for step in run):
                continue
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


def _words_in_order(needles, haystack):
    if not needles:
        return False
    words = match_key(haystack).split()
    pos = 0
    for needle in needles:
        try:
            pos = words.index(needle, pos) + 1
        except ValueError:
            return False
    return True


def _deferred_question(question, step, section):
    """Waive local QUD002 only with a verbatim deferral quote and no local section dependency."""
    quote = (question.deferred_quote or "").strip()
    if not quote or quote not in step.sentence.text:
        return False
    tokens = match_key(question.text).split()
    content = [w for w in tokens[1:] if len(w) >= 4]
    for other in section:
        if (
            other is not step
            and other.extraction.role == Role.INSTRUCTION
            and _words_in_order(content, other.sentence.text)
        ):
            return False
        if any(
            not pre.stated_in_text and _words_in_order(content, pre.proposition)
            for pre in other.extraction.prerequisites
        ):
            return False
    return True


def finalize(steps, config, decider):
    opened = {}  # question ID -> (text, first prose anchor, section)
    deferred = set()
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
    given_sources = set()
    if config.rule("RED001").enabled and any(
        persona.informativeness_floor > 0 for persona in config.require_personas().personas
    ):
        given_sources = _given_sources(steps)
    for _, group in groupby(steps, key=lambda s: s.sentence.section):
        section = list(group)
        _redundancy(section, config, given_sources)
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
                if _deferred_question(q, step, section):
                    deferred.add(q.id)
        if config.rule("QUD002").enabled and len(section) >= config.windows.min_section_sentences:
            for qid, (text, anchor, origin) in opened.items():
                if origin == section[0].sentence.section and qid not in deferred:
                    _emit(
                        anchor,
                        Signal(
                            rule_id="QUD002",
                            quote=text,
                            related=[section[-1].sentence.id],
                            detail=next(
                                (q.text for q in anchor.extraction.questions_opened if q.id == qid),
                                "",
                            ),
                        ),
                    )
