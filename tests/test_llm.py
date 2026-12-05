"""The OpenAI backend with a fake client: no network, no key."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from brainlint import cli
from brainlint.backends import BackendError, Recorder, ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import ResponseCache, Usage, make_openai_extractor, price_for
from brainlint.prompts import PROMPT_VERSION, SCHEMA, build_messages
from brainlint.sources import make_source
from tests.conftest import EN_CONFIG

ARTICLE = """\
# Why is JavaScript single-threaded?

JavaScript runs your code on one thread.

```js
setTimeout(cb, 0);
```

The event loop then picks the callback from the queue.
"""


class FakeResponses:
    """Stands in for ``client.responses`` of the OpenAI SDK (Responses API)."""

    def __init__(self, answer) -> None:
        self.answer = answer
        self.requests: list[dict] = []

    def create(self, **request):
        self.requests.append(request)
        text = json.dumps(self.answer(request))
        return SimpleNamespace(
            output=[SimpleNamespace(content=[SimpleNamespace(type="output_text", text=text)])],
            output_text=text,
            usage=SimpleNamespace(
                input_tokens=1000,
                output_tokens=100,
                input_tokens_details=SimpleNamespace(cached_tokens=200),
            ),
        )


def fake_client(answer=None) -> SimpleNamespace:
    def default(request):
        sentence = request["input"][1]["content"].rsplit("CURRENT SENTENCE:\n", 1)[1]
        used = [{"concept": "event_loop", "surface": "The event loop", "named": True}]
        return {
            "role": "mechanism",
            "introduced": [],
            "used": used if "event loop" in sentence else [],
            "prerequisites": [],
            "questions_opened": [],
            "questions_closed": [],
            "misconceptions": [],
            "claims": [sentence],
        }

    return SimpleNamespace(responses=FakeResponses(answer or default))


def config(**llm):
    return load_config(
        str(EN_CONFIG), overrides={"decider": "code", "llm": {"backend": "openai", **llm}}
    )


def run_once(client, cfg=None):
    cfg = cfg or config()
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("a.md", ARTICLE, "markdown"), cfg, extractor)
    return result, extractor


def test_schema_is_strict_everywhere() -> None:
    def walk(node):
        if node.get("type") == "object":
            assert node["additionalProperties"] is False
            assert set(node["required"]) == set(node["properties"])
            for child in node["properties"].values():
                walk(child)
        if node.get("type") == "array":
            walk(node["items"])

    walk(SCHEMA)


def test_request_uses_structured_output_and_the_configured_model() -> None:
    client = fake_client()
    run_once(client)
    request = client.responses.requests[0]
    assert request["model"] == "gpt-6-luna"
    assert request["reasoning"] == {"effort": "none"}
    assert request["store"] is False  # D24: the user's text is not stored at OpenAI
    assert request["text"]["format"]["type"] == "json_schema"
    assert request["text"]["format"]["strict"] is True


def test_prompt_holds_only_text_read_so_far_with_heading_and_code() -> None:
    client = fake_client()
    run_once(client)
    first, second = (r["input"][1]["content"] for r in client.responses.requests)
    assert "Why is JavaScript single-threaded?\n[The current sentence is the first" in first
    assert "event loop" not in first.split("VOCABULARY")[0]
    assert "The event loop then" not in first  # never later text
    # D18: the code block between the sentences is read context for the next sentence
    assert "setTimeout(cb, 0);" in second and "setTimeout(cb, 0);" not in first
    assert "- JavaScript runs your code on one thread." in second
    assert "[The current sentence is the first" not in second
    assert "CLAIMS READ SO FAR:\n- JavaScript runs your code on one thread." in second
    assert "- parallel_js:" in first  # the misconception watch list
    assert first.startswith("LANGUAGE: en") and "event_loop: event loop" in first


def test_second_run_is_served_from_cache() -> None:
    client = fake_client()
    first, _ = run_once(client)
    second, _ = run_once(client)
    assert len(client.responses.requests) == 2  # two sentences, called once each
    assert first.summary["llm"]["calls"] == 2
    assert second.summary["llm"] | {} == {
        **second.summary["llm"],
        "calls": 0,
        "cache_hits": 2,
        "input_tokens": 0,
        "estimated_cost_usd": 0.0,
    }
    assert first.diagnostics == second.diagnostics


def test_edited_sentence_misses_the_cache_only_where_input_changed() -> None:
    client = fake_client()
    run_once(client)
    cfg = config()
    extractor = make_openai_extractor(cfg.llm, client=client)
    edited = ARTICLE.replace("one thread", "a single thread")
    lint(make_source("a.md", edited, "markdown"), cfg, extractor)
    # both miss: the edited sentence, and the next one whose context (text read) changed
    assert extractor.usage.calls == 2
    again = make_openai_extractor(cfg.llm, client=client)
    lint(make_source("b.md", ARTICLE, "markdown"), cfg, again)
    assert len(client.responses.requests) == 4


def test_model_or_prompt_change_invalidates_the_cache() -> None:
    messages = [{"role": "user", "content": "x"}]
    assert ResponseCache.key("a", messages, {}) != ResponseCache.key("b", messages, {})
    assert ResponseCache.key("a", messages, {}) != ResponseCache.key(
        "a", messages, {"reasoning": {"effort": "none"}}
    )


def test_usage_and_cost_estimate() -> None:
    _, extractor = run_once(fake_client())
    usage = extractor.usage.to_dict()
    assert (usage["input_tokens"], usage["cached_input_tokens"], usage["output_tokens"]) == (
        2000,
        400,
        200,
    )
    # gpt-6-luna: 1600 * 0.10 + 400 * 0.01 + 200 * 0.50 per 1M tokens
    assert usage["estimated_cost_usd"] == pytest.approx(0.000264)
    assert Usage(model="unpriced").estimated_cost_usd is None
    assert price_for("gpt-5-nano-2025-08-07", {"gpt-5-nano": {"input": 1}}) == {"input": 1}


def test_offline_mode_uses_cache_and_never_needs_a_key(monkeypatch) -> None:
    run_once(fake_client())
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    _, extractor = run_once(None)
    assert extractor.usage.cache_hits == 2
    with pytest.raises(BackendError, match="BRAINLINT_OFFLINE=1 and no cached response for s1"):
        cfg = config()
        lint(make_source("c.md", "Unseen.", "markdown"), cfg, make_openai_extractor(cfg.llm))


def test_missing_key_exits_2_with_how_to(capsys, tmp_path) -> None:
    article = tmp_path / "a.md"
    article.write_text("Text.", encoding="utf-8")
    code = cli.main(["check", str(article), "--config", str(EN_CONFIG), "--backend", "openai"])
    err = capsys.readouterr().err
    assert code == 2
    assert "OPENAI_API_KEY" in err and "export OPENAI_API_KEY=sk-..." in err
    assert "BRAINLINT_OFFLINE=1" in err and "--backend replay" in err


def test_key_env_name_is_configurable(capsys, tmp_path) -> None:
    with pytest.raises(BackendError, match="MY_KEY"):
        make_openai_extractor(config(api_key_env="MY_KEY").llm)


def test_refusal_and_bad_json_are_backend_errors() -> None:
    client = fake_client()
    response = SimpleNamespace(output=[], output_text="{", usage=None)
    client.responses.create = lambda **request: response
    with pytest.raises(BackendError, match="invalid JSON"):
        run_once(client)
    response.output_text = '"a string"'
    with pytest.raises(BackendError, match="not an object"):
        run_once(client)
    refusal = SimpleNamespace(type="refusal", refusal="no")
    response.output = [SimpleNamespace(content=[refusal])]
    with pytest.raises(BackendError, match="refused the extraction: no"):
        run_once(client)

    def boom(**request):
        raise TimeoutError("slow")

    client.responses.create = boom
    with pytest.raises(BackendError, match="OpenAI request failed: TimeoutError"):
        run_once(client)


def test_recording_replays_to_the_same_extractions(tmp_path) -> None:
    from brainlint.backends import save_recording

    cfg = config()
    records: list = []
    extractor = Recorder(make_openai_extractor(cfg.llm, client=fake_client()), records)
    live = lint(make_source("a.md", ARTICLE, "markdown"), cfg, extractor)
    path = tmp_path / "fx.json"
    save_recording(path, records, source="a.md", config=cfg)
    fixture = ReplayFixture.load(path)
    assert fixture.recorded_with["model"] == "gpt-6-luna"
    assert fixture.recorded_with["prompt_version"] == PROMPT_VERSION
    assert fixture.extractions[0].raw["claims"] == ["JavaScript runs your code on one thread."]
    replay_cfg = load_config(
        str(EN_CONFIG), overrides={"llm": {"backend": "replay", "fixtures": str(path)}}
    )
    replayed = lint(make_source("a.md", ARTICLE, "markdown"), replay_cfg, ReplayExtractor(fixture))
    assert replayed.analysis.steps[1].extraction == live.analysis.steps[1].extraction
    assert live.analysis.steps[1].extraction.used[0].span is not None


def test_build_messages_marks_unknown_language_as_english_prompt() -> None:
    from brainlint.backends import ExtractionContext
    from brainlint.models import Sentence

    context = ExtractionContext(language="de", read_so_far=(), known_concepts=(), open_questions=())
    sentence = Sentence(id="s1", text="Hallo.", span=(0, 6), section=0)
    system, user = build_messages(context, sentence)
    assert system["content"].startswith("You annotate")
    assert user["content"].endswith("CURRENT SENTENCE:\nHallo.")


def test_offline_version_pins_every_lookup(monkeypatch):
    from brainlint.models import Sentence
    from brainlint.prompts import ANSWER, EXPERIMENT, INFERENCE, V2_SCHEMA, V4_SCHEMA

    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    monkeypatch.setenv("BRAINLINT_OFFLINE_VERSION", "extract-v2")
    extractor = make_openai_extractor(config().llm)
    sentence = Sentence(id="s2", text="Read the dial.", span=(0, 14), section=0)
    old = [{"role": "system", "content": "annotate"}, {"role": "user", "content": "old context"}]
    v4_sys = "annotate\n\n" + INFERENCE["en"] + "\n\n" + EXPERIMENT["en"]
    current = [old[0] | {"content": v4_sys + "\n\n" + ANSWER["en"]}, old[1]]
    opts = extractor._options()
    cache = extractor.cache
    cache.put(cache.key(extractor.model, current, opts), {"raw": {"source": "new"}})
    cache.put(
        cache.key(extractor.model, old, opts, version="extract-v2", schema=V2_SCHEMA),
        {"raw": {"source": "old"}},
    )
    cache.put(
        cache.key(
            extractor.model,
            [old[0] | {"content": v4_sys}, old[1]],
            opts,
            version="extract-v4",
            schema=V4_SCHEMA,
        ),
        {"raw": {"source": "v4"}},
    )
    assert extractor.raw_response(current, sentence) == {"source": "old"}
    monkeypatch.setenv("BRAINLINT_OFFLINE_VERSION", "extract-v4")
    assert make_openai_extractor(config().llm).raw_response(current, sentence) == {"source": "v4"}
    monkeypatch.setenv("BRAINLINT_OFFLINE_VERSION", "extract-v2")
    changed = [current[0], old[1] | {"content": "different context"}]
    cache.put(cache.key(extractor.model, changed, opts), {"raw": {"source": "different"}})
    with pytest.raises(BackendError, match="Selected extract-v2"):
        extractor.raw_response(changed, sentence)
    monkeypatch.setenv("BRAINLINT_OFFLINE_VERSION", PROMPT_VERSION)
    assert make_openai_extractor(config().llm).raw_response(current, sentence) == {"source": "new"}
    monkeypatch.delenv("BRAINLINT_OFFLINE_VERSION")
    auto = make_openai_extractor(config().llm)
    old_context = [old[0], old[1] | {"content": "another context"}]
    cache.put(
        cache.key(auto.model, old_context, opts, version="extract-v2", schema=V2_SCHEMA),
        {"raw": {"source": "legacy"}},
    )
    assert auto.raw_response([current[0], old_context[1]], sentence) == {"source": "legacy"}
    assert auto.usage.to_dict()["prompt_version"] == "extract-v2"
    auto.raw_response(current, sentence)
    assert auto.usage.to_dict()["prompt_version"] == "mixed"
    assert auto.usage.to_dict()["response_versions"] == {"extract-v2": 1, PROMPT_VERSION: 1}
    monkeypatch.setenv("BRAINLINT_OFFLINE_VERSION", "typo")
    with pytest.raises(BackendError, match="must be"):
        make_openai_extractor(config().llm)
    monkeypatch.delenv("BRAINLINT_OFFLINE")
    with pytest.raises(BackendError, match="requires BRAINLINT_OFFLINE=1"):
        make_openai_extractor(config().llm)


@pytest.mark.parametrize("pinned", [False, True])
def test_repair_observations_validate_reference_and_quote_in_current_prefix(monkeypatch, pinned):
    from brainlint.backends import EarlierPremise, ExtractionContext
    from brainlint.models import Sentence
    from brainlint.prompts import REPAIR_VERSION

    previous = Sentence(id="s1", text="It stays open.", span=(0, 14), section=0)
    current = Sentence(id="s2", text="The latch is engaged.", span=(15, 36), section=0)
    premise = EarlierPremise(previous, "The latch holds the door open.")
    context = ExtractionContext("en", (previous,), (), (), prior_premises=(premise,))
    yes = dict(number=1, same_participants=True, same_relation=True, evidence=current.text)
    raw = fake_client().responses.answer(
        {"input": [{}, {"content": "CURRENT SENTENCE:\n" + current.text}]}
    )
    raw["repairs"] = [
        yes,
        yes | {"number": 2},
        yes | {"evidence": previous.text},
        yes | {"same_relation": False},
        yes | {"same_participants": False},
    ]
    client = fake_client(lambda request: raw)
    extractor = make_openai_extractor(config().llm, client=client)
    result = extractor.extract(current, context)
    assert [(r.earlier, r.premise, r.evidence) for r in result.repairs] == [
        ("s1", premise.proposition, current.text)
    ]
    (request,) = client.responses.requests
    assert request["input"][1]["content"].endswith("CURRENT SENTENCE:\n" + current.text)
    assert extractor.usage.calls == 1 and extractor.last_prompt_version == REPAIR_VERSION
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    if pinned:
        monkeypatch.setenv("BRAINLINT_OFFLINE_VERSION", PROMPT_VERSION)
    offline = make_openai_extractor(config().llm)
    assert offline.extract(current, context) == result
    assert offline.usage.calls == 0


def test_answer_observations_validate_scope_info_and_verbatim_evidence(monkeypatch):
    from brainlint.backends import ExtractionContext
    from brainlint.models import OpenQuestion, Sentence

    question = OpenQuestion(id="s1.q1", text="How do I archive the logs?", opened_at="s1")
    code_block = "```sh\nlogtool archive /var/log/app\n```"
    current = Sentence(
        id="s2",
        text="Run that command before rotating the disk.",
        span=(0, 42),
        section=0,
    )
    context = ExtractionContext("en", (), (), (question,), code=(code_block,))
    valid_code = dict(
        question_id="s1.q1",
        same_subject_and_scope=True,
        answers_requested_info=True,
        evidence="logtool archive /var/log/app",
    )
    raw = fake_client().responses.answer(
        {"input": [{}, {"content": "CURRENT SENTENCE:\n" + current.text}]}
    )
    raw["answers"] = [
        valid_code | {"same_subject_and_scope": False},
        valid_code | {"answers_requested_info": False},
        valid_code | {"evidence": "not in source or code"},
        valid_code | {"question_id": "s9.q9"},
        valid_code,
    ]
    client = fake_client(lambda request: raw)
    extractor = make_openai_extractor(config().llm, client=client)
    result = extractor.extract(current, context)
    assert [(a.question_id, a.evidence) for a in result.answers] == [
        ("s1.q1", "logtool archive /var/log/app")
    ]
    assert result.questions_closed == ["s1.q1"]


def test_answer_observations_reject_reversed_order():
    from brainlint.backends import ExtractionContext
    from brainlint.models import OpenQuestion, Sentence

    question = OpenQuestion(id="s1.q1", text="Does alpha precede beta?", opened_at="s1")
    current = Sentence(id="s2", text="beta precede alpha.", span=(0, 19), section=0)
    context = ExtractionContext("en", (), (), (question,))
    raw = fake_client().responses.answer(
        {"input": [{}, {"content": "CURRENT SENTENCE:\n" + current.text}]}
    )
    raw["answers"] = [
        {
            "question_id": "s1.q1",
            "same_subject_and_scope": True,
            "answers_requested_info": True,
            "evidence": "beta precede alpha",
        }
    ]
    extractor = make_openai_extractor(config().llm, client=fake_client(lambda request: raw))
    result = extractor.extract(current, context)
    assert result.answers == []
    assert result.questions_closed == []
