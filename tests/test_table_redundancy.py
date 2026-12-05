import pytest

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from brainlint.splitter import split_source
from tests.test_term_evidence import ConfidentPredicate


@pytest.mark.parametrize("method", ["code", "decisions"])
@pytest.mark.parametrize(
    ("lang", "heading", "value", "keys", "lookup", "repeated"),
    [
        ("en", "Station", "Route", ("Alder", "Birch"), "North", "Both trains run north."),
        ("ru", "Глазурь", "Печь", ("Янтарь", "Нефрит"), "Вторая", "Обжиг завершён."),
    ],
)
def test_lookup_cells_survive_redundancy_advice(
    method, lang, heading, value, keys, lookup, repeated
):
    text = (
        f"| {heading} | {value} |\n| --- | --- |\n"
        f"| [{keys[0]}](one) | {lookup} |\n| [{keys[1]}](two) | {lookup} |\n"
        f"| Z | {repeated} {repeated} |\n"
        f"| X | [{lookup}. {repeated}](three) |\n\n"
        f"{repeated} {repeated}"
    )
    source = make_source("article.md", text, "markdown")
    _, sentences = split_source(source)
    # Exercise both the repeated-claim rule and the five-step low-load window.
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": s.text, "extraction": {"role": "paraphrase", "claims": [s.text]}}
                for s in sentences
            ]
        }
    )
    config = load_config(
        overrides={
            "lang": lang,
            "rules": {"RED001": {"enabled": True, "params": {"method": method}}},
            "personas": [
                {
                    "id": "target",
                    "stereotype": "reader",
                    "load_ceiling": 3,
                    "informativeness_floor": 1,
                }
            ],
        }
    )
    result = lint(
        source, config, ReplayExtractor(fixture), RuleDecider(config, ConfidentPredicate())
    )
    findings = [(d.rule_id, d.line, d.start, d.end) for d in result.diagnostics]
    row_repeat = text.index(repeated, text.index(repeated) + len(repeated))
    after_table = text.index(repeated, text.index("\n\n") + 2)
    assert findings == [
        ("RED001", 5, row_repeat, row_repeat + len(repeated)),
        ("RED001", 8, after_table, after_table + len(repeated)),
        ("RED001", 8, text.rindex(repeated), len(text)),
    ]
