import yaml

from scripts.compare_deciders import replay
from tests.test_golden_fixtures import GOLDEN


def test_temporal_example_and_explicit_earlier_reference():
    for case_id, sentence, readers in [
        ("en-04-filler", "s5", []),
        ("en-11-unknown-copy", "s2", ["novice", "target", "expert"]),
    ]:
        case = yaml.safe_load((GOLDEN / f"{case_id}.yaml").read_text())
        result = replay(case)
        affected = [
            p
            for d in result.diagnostics
            if d.rule_id == "REF001" and d.metrics["sentence"] == sentence
            for p in d.metrics["personas"]
        ]
        assert affected == readers
