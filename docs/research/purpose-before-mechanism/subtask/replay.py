"""Replay the ordinary prefix trace. The last step is the operation under study."""

import json
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

HERE = Path(__file__).parent
ORIGINAL = HERE.parent


def observe(name, lang, text, fixture):
    cfg = load_config(overrides={"lang": lang})
    result = lint(
        make_source(name, text, "markdown"), cfg, ReplayExtractor(fixture), RuleDecider(cfg)
    )
    steps = result.analysis.steps
    current = steps[-1]
    prior = steps[-2] if len(steps) >= 2 else None
    previous_ids = set(prior.extraction.concept_ids()) if prior else set()
    used = {r.concept: r.surface for r in current.extraction.used}
    findings = [
        d
        for d in result.diagnostics
        if d.rule_id == "QUD001" and d.metrics["sentence"] == current.sentence.id
    ]
    return {
        "case": name,
        "roles": [s.extraction.role for s in steps],
        "previous_questions": [q.text for q in prior.extraction.questions_opened] if prior else [],
        "closed": current.extraction.questions_closed,
        "previous_ids": sorted(previous_ids),
        "carried_by_use": {k: used[k] for k in sorted(previous_ids & used.keys())},
        "introduced": [r.surface for r in current.extraction.introduced],
        "premises": [p.model_dump(exclude_defaults=True) for p in current.extraction.prerequisites],
        "purpose_events": [
            event
            for s in steps
            for event in s.personas[0].reading_events
            if event["kind"] == "purpose"
        ],
        "candidate": any(s.rule_id == "QUD001" for s in current.personas[0].decision.candidates),
        "displayed": [[d.line, d.column] for d in findings],
    }


def main():
    readme = ReplayFixture.load(ORIGINAL / "readme-replay.json")
    text = "# brainlint\n\n" + " ".join(r.text for r in readme.extractions)
    rows = [observe("README", "en", text, readme)]
    expected = [False]
    for line in (ORIGINAL / "controls.jsonl").read_text().splitlines():
        case = json.loads(line)
        fx = ReplayFixture.model_validate({"extractions": case["extractions"]})
        text = "\n\n".join(r.text for r in fx.extractions)
        rows.append(observe(case["lang"] + "-" + case["name"], case["lang"], text, fx))
        expected.append(case["expect_qud001"])
    for row, warn in zip(rows, expected, strict=True):
        row["frozen_warning"] = warn
        print(json.dumps(row, ensure_ascii=False))
    for key, sentences in json.loads((HERE / "inputs.json").read_text()).items():
        fx = ReplayFixture.load(HERE / f"{key}.json")
        assert [r.text for r in fx.extractions] == sentences
        print(
            json.dumps(
                observe(key, fx.recorded_with["lang"], "\n\n".join(sentences), fx),
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
