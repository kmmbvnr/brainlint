import pytest

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.reader import word_count
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source


class BeforeDecision(RuleDecider):
    """Capture what the decider actually had before it read the current sentence."""

    def __init__(self, config):
        super().__init__(config)
        self.states = []

    def decide(self, sentence, extraction, persona, state):
        self.states.append(state.concepts["tool"].model_copy(deep=True))
        return super().decide(sentence, extraction, persona, state)


@pytest.mark.parametrize(
    ("lang", "name", "first", "aside", "unnamed", "target", "definition"),
    [
        (
            "en",
            "capstan",
            "Inspect the capstan.",
            "Tighten both hooks.",
            "Oil it.",
            "Turn the capstan.",
            "A capstan pulls a rope.",
        ),
        (
            "ru",
            "ворот",
            "Осмотрите ворот.",
            "Подтяните оба крюка.",
            "Смажьте его.",
            "Поверните ворот.",
            "Ворот тянет трос.",
        ),
    ],
)
@pytest.mark.parametrize("level", [0, 1, 2])
def test_grounded_name_exposure_is_distinct_from_learning(
    lang, name, first, aside, unnamed, target, definition, level
):
    config = load_config(
        overrides={
            "lang": lang,
            "concepts": {"tool": name},
            "memory": {f"reading_rate_wpm_{lang}": 1, "hot_window_clauses": 1},
            "rules": {"MEM001": {"enabled": True}},
            "personas": [
                {
                    "id": "target",
                    "stereotype": "reader",
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                    "overlay": {"tool": level},
                }
            ],
        }
    )
    ref = {"concept": "tool", "surface": name}
    rows = [
        (first, {"used": [ref, ref]}),
        (aside, {"used": [ref]}),  # Claimed name is absent from the source.
        (unnamed, {"used": [{**ref, "surface": unnamed.split()[-1][:-1], "named": False}]}),
        (target, {"used": [ref]}),
        (definition, {"role": "definition", "introduced": [ref]}),
        (aside, {}),
        (target, {"used": [ref]}),
    ]

    def run_prefix(n):
        selected = rows[:n]
        source = make_source("memo.txt", "\n\n".join(s for s, _ in selected), "text")
        fixture = ReplayFixture.model_validate(
            {"extractions": [{"text": s, "extraction": e} for s, e in selected]}
        )
        decider = BeforeDecision(config)
        result = lint(source, config, ReplayExtractor(fixture), decider)
        exposures = [
            event
            for event in result.analysis.reader_outcomes[0]["history"]
            if event["kind"] == "named_exposure"
        ]
        return result, exposures, decider.states

    result, exposures, states = run_prefix(len(rows))
    assert not states[0].mentions
    assert states[3].level == level and not states[3].taught
    assert states[3].cold is (level == 1)
    assert not any(d.rule_id == "MEM001" and d.line < 13 for d in result.diagnostics)
    assert result.analysis.steps[3].personas[0].load == int(level < 2)
    assert result.analysis.steps[3].personas[0].reactivated == ()
    assert run_prefix(3)[1] == exposures[: int(level == 1)]
    first_end = 60 * word_count(first)
    if level == 1:
        assert states[3].mentions == [first_end]
        assert [e["sentence"] for e in exposures] == ["s1", "s4"]
        assert [e["line"] for e in exposures] == [1, 7]
        assert [e["end_seconds"] for e in exposures] == [
            60 * sum(word_count(s) for s, _ in rows[:n]) for n in (1, 4)
        ]
        for e in exposures:
            assert result.source_text[e["start"] : e["end"]] == e["source"] == name
    else:
        assert not states[3].mentions and not exposures
    # Only a genuine teaching step starts the reminder clock. Earlier mentions do
    # not rehearse a relation that has not yet appeared.
    assert states[-1].taught
    if level < 2:
        assert states[-1].mentions == [60 * sum(word_count(s) for s, _ in rows[:5])]
        assert [
            (d.line, d.metrics["related"]) for d in result.diagnostics if d.rule_id == "MEM001"
        ] == [(13, ["s5"])]
    else:
        assert not states[-1].mentions
        assert all(d.rule_id != "MEM001" for d in result.diagnostics)


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("Inspect the compartment. Inspect the compartment and the part.", "part"),
        ("Проверьте бортовой отсек. Проверьте бортовой отсек и борт.", "борт"),
    ],
)
def test_name_must_match_whole_source_words(text, name):
    config = load_config(
        overrides={
            "concepts": {"tool": name},
            "personas": [
                {
                    "id": "target",
                    "stereotype": "reader",
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                    "overlay": {"tool": 1},
                }
            ],
        }
    )
    first, second = text.split(". ", 1)
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": s, "extraction": {"used": [{"concept": "tool", "surface": name}]}}
                for s in [first + ".", second]
            ]
        }
    )
    result = lint(make_source("article", text, "text"), config, ReplayExtractor(fixture))
    events = [
        e for e in result.analysis.reader_outcomes[0]["history"] if e["kind"] == "named_exposure"
    ]
    assert [(e["sentence"], e["start"], e["source"]) for e in events] == [
        ("s2", text.rindex(name), name)
    ]
