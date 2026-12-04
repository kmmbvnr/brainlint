"""Replay the same question-shaped string in prose and in a bibliography."""

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import analyze
from brainlint.sources import make_source
from brainlint.splitter import split_source

question = "Can a jar leak?"
for heading, last in [
    ("References", "[1] Vale. [Can a jar leak?](https://example.org/jars)"),
    ("Unresolved safety checks", question),
]:
    source = make_source(
        "handbook.md",
        f"# Inventory\n\nRecord the batch number.\n\n## {heading}\n\n{last}\n",
        "markdown",
    )
    rows = []
    for s in split_source(source)[1]:
        extraction = {"role": "claim"}
        if question in s.text:
            extraction = {
                "role": "open_question",
                "questions_opened": [{"id": f"{s.id}.q1", "text": question}],
            }
        rows.append({"text": s.text, "extraction": extraction})
    analysis = analyze(source, load_config(), ReplayExtractor(ReplayFixture(extractions=rows)))
    print(heading, analysis.reader_outcomes[0]["open_questions"])
