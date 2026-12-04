"""Compare QUD001 on the final step with each frozen reader judgment, offline."""

import json
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

HERE = Path(__file__).parent


def check(name, lang, expected, fixture):
    config = load_config(overrides={"lang": lang})
    text = "\n\n".join(row.text for row in fixture.extractions)
    result = lint(
        make_source(name, text, "markdown"), config, ReplayExtractor(fixture), RuleDecider(config)
    )
    last = result.analysis.steps[-1].personas[0]
    observed = any(signal.rule_id == "QUD001" for signal in last.decision.candidates)
    print(f"{lang} {name:20} expected={int(expected)} observed={int(observed)}")
    return expected == observed


def main():
    results = [check("README", "en", False, ReplayFixture.load(HERE / "readme-replay.json"))]
    for line in (HERE / "controls.jsonl").read_text().splitlines():
        case = json.loads(line)
        fixture = ReplayFixture.model_validate({"extractions": case["extractions"]})
        results.append(check(case["name"], case["lang"], case["expect_qud001"], fixture))
    print(f"{sum(results)} of {len(results)} judgments match")
    return int(not all(results))


if __name__ == "__main__":
    raise SystemExit(main())
