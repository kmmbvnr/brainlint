"""Run the shipped postpass on a private projection of each reader's needed questions."""

from copy import deepcopy
from dataclasses import replace

from brainlint.rules.postpass import finalize

QUD = {"QUD002", "QUD003"}


def reader_finalize(relations, ledger):
    def apply(steps, config, decider):
        finalize(steps, config, decider)
        for index, reader in enumerate(config.require_personas().personas):
            projected = []
            need = {}
            history = []
            for step in steps:
                original = step.extraction
                for qid in original.questions_closed:
                    need.pop(qid, None)
                questions = []
                heading = step.heading_question
                for q in ([heading] if heading else []) + list(original.questions_opened):
                    if q.bibliography_span:
                        continue
                    status = relations(reader, step, q)
                    if status in ("covered", "outside"):
                        if q is heading:
                            heading = None
                        continue
                    need[q.id] = q.text
                    if q is not heading:
                        questions.append(q)
                history.append(dict(need))
                clone = deepcopy(step)
                for person in clone.personas:
                    person.decision.signals.clear()
                projected.append(
                    replace(
                        clone,
                        heading_question=heading,
                        extraction=original.model_copy(update={"questions_opened": questions}),
                    )
                )
            finalize(projected, config, decider)
            for actual, private in zip(steps, projected, strict=True):
                signals = actual.personas[index].decision.signals
                signals[:] = [s for s in signals if s.rule_id not in QUD]
                signals.extend(
                    s for s in private.personas[index].decision.signals if s.rule_id in QUD
                )
            ledger[reader.id] = history

    return apply
