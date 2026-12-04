"""Run with BRAINLINT_OFFLINE=1 python docs/research/replay_heading_questions.py."""

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import analyze
from brainlint.sources import make_source


def check(heading, question, answer, *, closes=True):
    rows = [
        {
            "text": question,
            "extraction": {
                "role": "open_question",
                "questions_opened": [{"id": "s1.q1", "text": question}],
            },
        },
        {
            "text": answer,
            "extraction": {"role": "claim", "questions_closed": ["s1.q1"] if closes else []},
        },
    ]
    source = make_source("control.md", f"# {heading}\n\n{question}\n\n{answer}", "markdown")
    result = analyze(source, load_config(), ReplayExtractor(ReplayFixture(extractions=rows)))
    return [q["text"] for q in result.reader_outcomes[0]["open_questions"]]


if __name__ == "__main__":
    for heading in ("Why does the float stick?", "Why does the float sink?"):
        print(check(heading, "What makes the float jam?", "A bent guide pin blocks its travel."))
    print(
        check(
            "Labels",
            "What is the fault called?",
            "Technicians use the Lift procedure to free it.",
            closes=False,
        )
    )
    print(
        check(
            "Labels",
            "What is the fault called?",
            "The maintenance manual calls the fault Pin Bind.",
        )
    )
