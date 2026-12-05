import yaml

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import read_source
from tests.test_golden_fixtures import FIXTURES, GOLDEN


def test_temporal_example_and_explicit_earlier_reference():
    for case_id, sentence, readers in [
        ("en-04-filler", "s5", []),
        ("en-11-unknown-copy", "s2", ["novice", "target", "expert"]),
    ]:
        case = yaml.safe_load((GOLDEN / f"{case_id}.yaml").read_text())
        cfg = load_config(
            overrides={
                "lang": case["language"],
                "personas": case["personas"],
                "concepts": case["concepts"],
                "rules": {"REF001": {"enabled": True}},
                "llm": {"backend": "replay", "fixtures": str(FIXTURES / f"{case_id}.json")},
            }
        )
        result = lint(read_source(str(GOLDEN / case["text"])), cfg, decider=RuleDecider(cfg))
        affected = [
            p
            for d in result.diagnostics
            if d.rule_id == "REF001" and d.metrics["sentence"] == sentence
            for p in d.metrics["personas"]
        ]
        assert affected == readers
