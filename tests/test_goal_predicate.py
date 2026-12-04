from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

import pytest
import yaml

import brainlint
from brainlint import cli
from brainlint.backends import BackendError
from brainlint.goals import DecisionsBackend, probability, request_key
from brainlint.models import Extraction, ReaderState, Sentence
from scripts.record_decisions import OUT, RECORDS, requests
from tests.test_golden_fixtures import GOLDEN


def goal_case(tmp_path, case_id, *, isolated=True, threshold=0.5):
    """Pair #24's single-predicate, first-repetition responses with their exact reader inputs."""
    case = yaml.safe_load((GOLDEN / f"{case_id}.yaml").read_text())
    folder = tmp_path / case_id
    folder.mkdir(exist_ok=True)
    shutil.copyfile(OUT / "supplement" / f"{case_id}.json", folder / "extraction.json")
    with gzip.open(RECORDS, "rt") as stream:
        records = {
            tuple(r["key"][:3]): r["response"]
            for r in map(json.loads, stream)
            if r["key"][0] == case_id and r["key"][3] == 1
        }
    responses = {}
    for idx, body in requests(case):
        if idx[-1] == "shared":
            continue
        payload = json.loads(body["input"])
        state = payload["readers"][idx[-1]]["state"]
        for field in ("claims", "beliefs"):
            if field in state:
                state[field].sort()
        body["input"] = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        responses[request_key(body)] = records[idx]
    (folder / "goals.json").write_text(json.dumps({"goal_responses": responses}))
    rules = {rule: {"enabled": False} for rule in brainlint.REGISTRY} if isolated else {}
    rules["RED002"] = {"enabled": True, "params": {"threshold": threshold}}
    path = tmp_path / "brainlint.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "lang": case["language"],
                "concepts": case["concepts"],
                "personas": case["personas"],
                "rules": rules,
                "llm": {"backend": "replay", "fixtures": str(folder)},
            }
        )
    )
    return GOLDEN / case["text"], path


@pytest.mark.parametrize(
    ("case_id", "expected"),
    [("en-12-panel-colour", ["novice", "target"]), ("ru-12-helpful-aside", [])],
)
def test_cli_api_on_research_recordings(tmp_path, capsys, case_id, expected):
    article, path = goal_case(tmp_path, case_id)
    text = article.read_text()
    config = brainlint.load_config(str(path))
    ds = brainlint.check_text(text, config=config, kind="markdown")
    assert cli.main(["check", str(article), "--config", str(path), "--format", "json"]) == bool(ds)
    result = json.loads(capsys.readouterr().out)
    usage = result["texts"][0]["summary"]["llm"]
    assert (usage["calls"], usage["decisions"]["replayed"]) == (0, 9)
    if expected:
        (d,) = ds
        assert d.metrics["personas"] == expected and d.severity == "warning"
        assert d.metrics["sentence"] == "s2" and text[d.start : d.end].startswith("Administrators")
        assert result["diagnostics"][0]["message"] == d.message
        assert "Recover my lost file" in d.message and "separate note" in d.message
    else:
        assert not ds and result["diagnostics"] == []


def test_threshold_priority_and_changed_goal_cache_miss(tmp_path):
    article, path = goal_case(tmp_path, "en-12-panel-colour", threshold=0.9)
    config = brainlint.load_config(str(path))
    text = article.read_text()
    assert not brainlint.check_text(text, config=config, kind="markdown")
    article, path = goal_case(tmp_path, "en-12-panel-colour", isolated=False)
    analysis = brainlint.analyze_text(
        text, config=brainlint.load_config(str(path)), kind="markdown"
    )
    for reader in analysis.steps[1].personas[:2]:
        assert "RED002" in [*reader.rule_ids, *reader.decision.also]
    settings = yaml.safe_load(path.read_text())
    settings["personas"][0]["goal"] = "Maintain the panel."
    with pytest.raises(BackendError, match="no recorded RED002 decision"):
        brainlint.check_text(
            text, config=brainlint.load_config(overrides=settings), kind="markdown"
        )


def test_refusal_cache_usage_and_offline_miss(monkeypatch, tmp_path):
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path))
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    settings = brainlint.load_config(str(Path("examples/en/brainlint.yaml")))
    persona = settings.personas.primary
    sentence = Sentence(id="s1", text="A sidebar.", section=0, span=(0, 10))
    inputs = sentence, Extraction(), persona, ReaderState.from_persona(persona)

    class Client:
        def post(self, path, *, cast_to, body):
            assert path == "/decisions" and cast_to is dict
            assert list(json.loads(body["input"])["readers"]) == [persona.id]
            return {
                "answers": [{"name": body["questions"][0]["name"], "type": "refusal"}],
                "usage": {
                    "input_tokens": 1000,
                    "input_tokens_details": {"cached_tokens": 100, "cache_write_tokens": 200},
                },
            }

    predicate = DecisionsBackend(settings.llm["pricing"], client=Client())
    assert predicate.evaluate(*inputs) is None
    assert predicate.summary()["calls"] == 1 and predicate.summary()["refusals"] == 1
    assert predicate.summary()["estimated_cost_usd"] == pytest.approx(0.000096)
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    cached = DecisionsBackend(settings.llm["pricing"])
    assert cached.evaluate(*inputs) is None
    assert (cached.summary()["cache_hits"], cached.summary()["calls"]) == (1, 0)
    with pytest.raises(BackendError, match="no cached RED002"):
        cached.evaluate(sentence.model_copy(update={"text": "Other text."}), *inputs[1:])
    with pytest.raises(BackendError, match="invalid Decisions"):
        probability({"answers": []}, "target_RED002")


def test_api_abstains_on_recorded_refusal_and_skips_blank_goal(tmp_path):
    article, config_path = goal_case(tmp_path, "en-12-panel-colour")
    response_path = tmp_path / "en-12-panel-colour/goals.json"
    fixture = json.loads(response_path.read_text())
    for response in fixture["goal_responses"].values():
        for answer in response["answers"]:
            answer.update(type="refusal")
            answer.pop("probability", None)
    response_path.write_text(json.dumps(fixture))
    settings = yaml.safe_load(config_path.read_text())
    settings["personas"][0]["goal"] = " "
    config = brainlint.load_config(overrides=settings)
    result = brainlint.analyze_text(article.read_text(), config=config, kind="markdown")
    usage = result.usage["decisions"]
    assert (usage["refusals"], usage["replayed"], usage["calls"]) == (6, 6, 0)
    assert all(not p.rule_ids for step in result.steps for p in step.personas)


def test_failed_input_discards_recorded_decisions(tmp_path, capsys):
    article, config = goal_case(tmp_path, "en-12-panel-colour")
    partial = tmp_path / "partial.md"
    partial.write_text(article.read_text() + "\n\nInspect the unrecorded ticket.")
    recording = tmp_path / "record.json"
    assert (
        cli.main(["check", str(partial), "--config", str(config), "--record", str(recording)]) == 2
    )
    assert "no recorded extraction" in capsys.readouterr().err
    saved = json.loads(recording.read_text())
    assert saved["goal_responses"] == {}
    assert saved["extractions"] == []
