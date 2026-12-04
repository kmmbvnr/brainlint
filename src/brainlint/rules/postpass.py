"""Resolve candidate findings after extraction, then evaluate windows and sections."""

from __future__ import annotations

from itertools import groupby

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
            if any(decider.mentions(q.text, refs) for q in e.questions_opened):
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
    return []


def _sentence_findings(section, config, decider):
    previous = {}
    for n, step in enumerate(section):
        current = {}
        for reader in step.personas:
            d = reader.decision
            surviving = []
            for signal in d.candidates:
                width = (
                    config.windows.example_sentences
                    if signal.rule_id == "LOD001"
                    else config.windows.late_resolution_sentences
                )
                related = _resolution(signal, step, section[n + 1 : n + 1 + width], decider)
                prior = previous.get(reader.persona_id)
                if (
                    not related
                    and prior
                    and prior.rule_id == signal.rule_id
                    and signal.rule_id in ("LOD003", "REF001")
                    and set(signal.concepts).issubset(prior.concepts)
                ):
                    related = [section[n - 1].sentence.id]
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
            return step.personas[i].load < floor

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


def finalize(steps, config, decider):
    opened = {}  # question ID -> (text, first prose anchor, section)
    threshold = config.rule("QUD003").params["max_open_questions"]

    def open_question(step, qid, text):
        before = len(opened)
        opened[qid] = (text, step, step.sentence.section)
        if config.rule("QUD003").enabled and before <= threshold < len(opened):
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

    for _, group in groupby(steps, key=lambda s: s.sentence.section):
        section = list(group)
        _sentence_findings(section, config, decider)
        _redundancy(section, config)
        for step in section:
            e = step.extraction

            if step.heading_question:
                open_question(step, step.heading_question.id, step.heading_question.text)
            for qid in e.questions_closed:
                opened.pop(qid, None)
            for q in e.questions_opened:
                open_question(step, q.id, q.text)
        if config.rule("QUD002").enabled and len(section) >= config.windows.min_section_sentences:
            for text, anchor, origin in opened.values():
                if origin == section[0].sentence.section:
                    _emit(
                        anchor,
                        Signal(rule_id="QUD002", quote=text, related=[section[-1].sentence.id]),
                    )
