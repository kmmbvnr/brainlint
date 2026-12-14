"""Regression probes for changes made after observing the original outputs."""

import re

from astra422 import CHECKS, HEADER, HERE, RULES, paste, verify


def revised():
    library = (HERE.parents[2] / "prompts" / "brainlint-prompts.md").read_text()
    sections = re.findall(r"```text\n(.*?)\n```", library, re.S)
    assert sections[-13] == HEADER
    tests = []
    for (rule, case), before, after in zip(CHECKS.items(), RULES, sections[-12:], strict=True):
        if before == after:
            continue
        for i in range(2):
            tests.append(
                (f"revised-{rule}-{i}", paste(*case[:2], case[2 + i], after, *case[4:]), 1500)
            )
    assert len(tests) == 6
    return tests


if __name__ == "__main__":
    from liveastra import review

    verify()
    for task in revised():
        review(task)
