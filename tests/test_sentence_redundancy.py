import pytest

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from brainlint.splitter import split_source


@pytest.mark.parametrize(
    ("lang", "claim", "filler", "repeat", "marker", "item", "extra"),
    [
        (
            "en",
            "Reeds float.",
            "So much for that.",
            "A reed stays afloat.",
            "Archive",
            "twine",
            "Twine sinks.",
        ),
        (
            "ru",
            "Лён намокает.",
            "Вот и всё.",
            "Лён впитывает воду.",
            "Архив",
            "пряжа",
            "Пряжа сохнет.",
        ),
    ],
)
def test_sentence_cuts_require_redundant_content(lang, claim, filler, repeat, marker, item, extra):
    source = make_source(
        "notes.md",
        f"{claim}\n\n{filler}\n\n{repeat}\n\n{extra}\n\n{extra}\n\n"
        f"{marker}: 12-B.\n\n[{marker}](archive)\n\n1. {item}. {filler}",
        "markdown",
    )
    _, sentences = split_source(source)
    observations = [
        ("claim", [claim]),
        ("filler", []),
        ("paraphrase", [claim]),
        ("paraphrase", []),
        ("paraphrase", [claim, extra]),
        ("filler", []),
        ("filler", []),
        ("filler", []),
        ("filler", []),
    ]
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": s.text, "extraction": {"role": role, "claims": claims}}
                for s, (role, claims) in zip(sentences, observations, strict=True)
            ]
        }
    )
    config = load_config(
        overrides={
            "lang": lang,
            "rules": {"RED001": {"enabled": True}},
            "personas": [
                {
                    "id": "target",
                    "stereotype": "reader",
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                }
            ],
        }
    )
    result = lint(source, config, ReplayExtractor(fixture), RuleDecider(config))
    assert [(d.rule_id, d.start) for d in result.diagnostics] == [
        ("RED001", source.text.index(filler)),
        ("RED001", source.text.index(repeat)),
        ("RED001", source.text.rindex(filler)),
    ]
