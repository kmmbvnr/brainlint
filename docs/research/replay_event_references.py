"""Offline counterfactual for #39. Run from the repository root with project dependencies."""

from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import read_source


def compare(lang, name, n):
    directory = Path("examples") / lang
    config = load_config(str(directory / "brainlint.yaml"))
    source = read_source(str(directory / (name + ".md")))
    fixture = ReplayFixture.load(directory / "fixtures" / (name + ".json"))
    for variant in ("recorded", "event"):
        if variant == "event":
            # Both annotated antecedents are events. All used entries on these two
            # rows are either the event mention or a surface copied from its source.
            fixture.extractions[n - 1].extraction.used = []
        result = lint(source, config, ReplayExtractor(fixture), RuleDecider(config))
        for index, step in enumerate(result.analysis.steps, 1):
            if (
                index in (n, n + 1)
                or (lang == "ru" and index == 10)
                or (lang == "en" and index == 9)
            ):
                print(
                    lang,
                    variant,
                    index,
                    [(p.persona_id, p.load, p.rule_ids, p.decision.also) for p in step.personas],
                )


if __name__ == "__main__":
    compare("en", "event-loop", 6)
    compare("ru", "hash-table", 7)
