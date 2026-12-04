"""Replay the supplied question signals from #153. Run as a module."""

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

QUESTION = "How can we tell whether the carriage has stopped?"
ANSWER = "An amber light turns on only when the carriage has stopped."


def run(long, variant):
    rows = []

    def add(text, **signals):
        rows.append({"text": text, "extraction": {"role": "claim", **signals}})

    add("Stand beside the guide rail.")
    if long:
        add("Locate the carriage.")
        add("Keep the reset switch within reach.")
    qid = f"s{len(rows) + 1}.q1"
    add(QUESTION, role="open_question", questions_opened=[{"id": qid, "text": QUESTION}])
    if variant == "repaired":
        add(ANSWER, questions_closed=[qid])
    elif variant == "wrong":
        add("The label is amber when the room light is on.")
    action = len(rows)
    dependent = variant != "independent"
    add("Reset the guide rail." if dependent else "Copy the label into the inventory.")
    if variant == "late":
        add(ANSWER, questions_closed=[qid])
    text = "# Resetting the guide rail\n\n" + "\n\n".join(row["text"] for row in rows)
    config = load_config(overrides={"lang": "en"})
    result = lint(
        make_source("rail", text, "markdown"),
        config,
        ReplayExtractor(ReplayFixture.model_validate({"extractions": rows})),
        RuleDecider(config),
    )
    opened = set()
    gated = []
    for i, step in enumerate(result.analysis.steps):
        signal = step.extraction
        opened.difference_update(signal.questions_closed)
        opened.update(q.id for q in signal.questions_opened)
        if i == action and dependent and qid in opened:
            gated.append(3 + 2 * i)
    return [(d.rule_id, d.line) for d in result.diagnostics], gated


if __name__ == "__main__":
    for long in (False, True):
        for case in ("missing", "repaired", "independent", "wrong", "late"):
            print("long" if long else "short", case, *run(long, case))
