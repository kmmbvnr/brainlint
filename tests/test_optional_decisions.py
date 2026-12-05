import json
import shutil

import yaml

import brainlint
from brainlint import cli
from brainlint.goals import request_key
from scripts.compare_joint import METHODS, Historical
from scripts.record_decisions import read_records, requests
from tests.test_golden_fixtures import FIXTURES, GOLDEN


def test_joint_cli_api_replay_uses_the_measured_layouts(tmp_path, capsys):
    case_id = "en-12-panel-colour"
    case = yaml.safe_load((GOLDEN / (case_id + ".yaml")).read_text())
    responses = {
        tuple(r["key"][:3]): r["response"]
        for r in read_records(expanded=True)
        if r["key"][0] == case_id and r["key"][3] == 1
    }
    recorded = {}
    for idx, body in requests(case, expanded=True):
        payload = json.loads(body["input"])
        for reader in payload["readers"].values():
            for field in ("beliefs", "claims"):
                if field in reader["state"]:
                    reader["state"][field].sort()
        body["input"] = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        recorded[request_key(body)] = responses[idx]
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "decisions.json").write_text(json.dumps({"goal_responses": recorded}))
    shutil.copyfile(FIXTURES / (case_id + ".json"), fixtures / "extractions.json")
    settings = {
        "lang": "en",
        "concepts": case["concepts"],
        "personas": case["personas"],
        "llm": {"backend": "replay", "fixtures": str(fixtures)},
        "rules": {
            **METHODS,
            "RED001": {**METHODS["RED001"], "enabled": True},
            "RED002": {"enabled": True},
        },
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(settings))
    article = GOLDEN / case["text"]
    config = brainlint.load_config(str(config_path))
    diagnostics = brainlint.check_text(article.read_text(), config=config, kind="markdown")
    assert cli.main(
        ["check", str(article), "--config", str(config_path), "--format", "json"]
    ) == bool(diagnostics)
    data = json.loads(capsys.readouterr().out)
    assert [(d.rule_id, d.metrics) for d in diagnostics] == [
        (d["rule_id"], d["metrics"]) for d in data["diagnostics"]
    ]
    usage = data["texts"][0]["summary"]["llm"]["decisions"]
    assert usage["replayed"] == 12  # one shared batch plus three individual batches per sentence
    assert usage["calls"] == 0


def test_confirmation_and_refusal_controls():
    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.linter import lint
    from brainlint.rules.decider import RuleDecider
    from brainlint.sources import make_source

    class Scores:
        def __init__(self):
            self.queries = []

        def answers(self, body, names, description):
            self.queries.append(names)
            sentence = json.loads(body["input"])["sentence"]
            scores = {
                "target_MIS001": None,
                "target_LOD003": float("token" in sentence),
                "target_RED001": 1.0,
            }
            return {name: scores[name] for name in names}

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

    settings = {
        "lang": "en",
        "rules": {**METHODS, "RED001": {**METHODS["RED001"], "enabled": True}},
        "concepts": {"token": "token"},
        "personas": [
            {
                "id": "target",
                "stereotype": "learner",
                "load_ceiling": 2,
                "informativeness_floor": 0,
                "misconceptions": [{"id": "immutable", "text": "Tokens are permanent."}],
            }
        ],
    }
    config = brainlint.load_config(overrides=settings)
    rows = [
        (
            "Use a token.",
            {
                "used": [{"concept": "token", "surface": "token"}],
                "misconceptions": [{"id": "immutable", "relation": "contradicts"}],
            },
        ),
        (
            "A token identifies a record.",
            {"role": "example", "introduced": [{"concept": "token", "surface": "token"}]},
        ),
        ("Caching matters.", {"role": "motivation"}),
        ("Servers take time to respond.", {"role": "claim", "claims": ["server latency"]}),
        (
            "Caching is a very important topic that every developer should understand.",
            {"role": "filler"},
        ),
    ]
    fixture = ReplayFixture.model_validate(
        {"extractions": [{"text": t, "extraction": e} for t, e in rows]}
    )
    backend = Scores()
    result = lint(
        make_source("doc", " ".join(t for t, _ in rows), "text"),
        config,
        ReplayExtractor(fixture),
        RuleDecider(config, backend),
    )
    assert backend.queries[:4] == [
        ["target_LOD003", "target_MIS001"],
        ["target_RED001"],
        ["target_LOD003"],
        ["target_RED001"],
    ]
    first, second, motivation, claim, filler = result.analysis.steps
    assert first.personas[0].decision.withdrawn == {"LOD003": ["s2"]}
    assert first.personas[0].rule_ids == []
    assert second.personas[0].rule_ids == []  # introduced term; a score cannot supply evidence
    for useful in (motivation, claim):
        assert "RED001" not in useful.personas[0].decision.also
        assert "RED001" not in useful.personas[0].rule_ids
    assert filler.personas[0].rule_ids == ["RED001"]


def test_recorded_scraper_introduction_survives_mixed_decisions():
    from brainlint.linter import lint
    from brainlint.rules.decider import RuleDecider
    from brainlint.sources import read_source

    case_id = "en-01-overload"
    case = yaml.safe_load((GOLDEN / (case_id + ".yaml")).read_text())
    records = {
        tuple(r["key"][:3]): r["response"]
        for r in read_records(expanded=True)
        if r["key"][0] == case_id and r["key"][3] == 1
    }
    config = brainlint.load_config(
        overrides={
            "lang": case["language"],
            "personas": case["personas"],
            "concepts": case["concepts"],
            "llm": {"backend": "replay", "fixtures": str(FIXTURES / (case_id + ".json"))},
            "rules": {
                **METHODS,
                "RED001": {**METHODS["RED001"], "enabled": True},
                "RED002": {"enabled": True},
            },
        }
    )
    historical = Historical(case_id, records)
    result = lint(
        read_source(str(GOLDEN / case["text"])), config, decider=RuleDecider(config, historical)
    )
    intro = result.analysis.steps[0]
    assert intro.extraction.role == "claim"
    assert {p.persona_id: p.rule_ids for p in intro.personas} == {
        "novice": [],
        "target": ["RED002"],
        "expert": [],
    }
