import pytest

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source


class ConfidentPredicate:
    def summary(self):
        return dict.fromkeys(
            (
                "calls",
                "cache_hits",
                "input_tokens",
                "cached_input_tokens",
                "output_tokens",
                "estimated_cost_usd",
            ),
            0,
        )

    def answers(self, body, names, description):
        return dict.fromkeys(names, 1.0)


@pytest.mark.parametrize("method", ["code", "decisions"])
@pytest.mark.parametrize(
    ("lang", "ordinary", "word", "technical", "term"),
    [
        ("en", "Consider the request.", "Consider", "Consider the protocol “Raft”.", "Raft"),
        ("ru", "Проверьте ответ.", "Проверьте", "Проверьте протокол «Raft».", "Raft"),
    ],
)
def test_only_supported_terms_in_commands(method, lang, ordinary, word, technical, term):
    action = {"concept": "new:action", "surface": word}
    rows = [
        (ordinary, [action]),
        (technical, [action, {"concept": "new:raft", "surface": term}]),
    ]
    config = load_config(
        overrides={
            "lang": lang,
            "personas": [
                {
                    "id": "target",
                    "stereotype": "reader",
                    "load_ceiling": 5,
                    "informativeness_floor": 0,
                }
            ],
            "rules": {"LOD003": {"params": {"method": method}}},
        }
    )
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": text, "extraction": {"role": "instruction", "used": refs}}
                for text, refs in rows
            ]
        }
    )
    result = lint(
        make_source("doc", ordinary + "\n\n" + technical, "markdown"),
        config,
        ReplayExtractor(fixture),
        RuleDecider(config, ConfidentPredicate()),
    )
    assert [s.personas[0].load for s in result.analysis.steps] == [0, 1]
    (finding,) = [d for d in result.diagnostics if d.rule_id == "LOD003"]
    (item,) = finding.metrics["evidence"]["target"]
    assert (finding.metrics["sentence"], item["quote"], item["object_id"]) == (
        "s2",
        term,
        "new:raft",
    )
    assert term in finding.message and word not in finding.message


@pytest.mark.parametrize(
    ("lang", "term", "inflected", "sentence", "ordinary"),
    [
        ("en", "promise", "promises", "Consider promises and queues.", "Consider"),
        ("ru", "очередь", "очередью", "Работайте с очередью и таймером.", "Работайте"),
    ],
)
def test_inflected_terms_and_load_use_the_same_evidence(lang, term, inflected, sentence, ordinary):
    from tests.test_rule_decider import evaluate

    extra = sentence.split()[-1].rstrip(".")
    result = evaluate(
        [
            (
                sentence,
                {
                    "used": [
                        {"concept": "new:action", "surface": ordinary},
                        {"concept": "term", "surface": inflected, "named": False},
                        {"concept": "second", "surface": extra},
                    ]
                },
            )
        ],
        overrides={"lang": lang, "concepts": {"known": "known", "term": term, "second": extra}},
    )
    reader = result.analysis.steps[0].personas[0]
    assert reader.load == 2
    term_signal, load_signal = reader.decision.candidates
    assert term_signal.quote == inflected
    assert load_signal.concepts == ["term", "second"]
    assert load_signal.detail == f"{inflected}, {extra}"
