"""Offline unit tests for the default iterative Decisions + Luna decider (D28, #356)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from brainlint import cli
from brainlint.backends import BackendError, build_backends
from brainlint.config import ConfigError, load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.reader_decider import LunaDecider
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source


class FakeLunaClient:
    """Offline stand-in for OpenAI SDK supporting both /decisions and responses.create."""

    def __init__(self, *, decisions_fn, stage2_fn, extract_fn=None) -> None:
        self._decisions_fn = decisions_fn
        self._stage2_fn = stage2_fn
        self._extract_fn = extract_fn or (lambda req: {"role": "claim", "claims": []})
        self.decisions_requests: list[dict] = []
        self.stage2_requests: list[dict] = []
        self.extract_requests: list[dict] = []
        self.responses = self

    def post(self, path: str, *, cast_to, body: dict):
        assert path == "/decisions"
        self.decisions_requests.append(body)
        answers = self._decisions_fn(body)
        return {
            "model": body["model"],
            "answers": answers,
            "usage": {
                "input_tokens": 200,
                "output_tokens": 0,
                "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            },
        }

    def create(self, **request):
        fmt_name = request.get("text", {}).get("format", {}).get("name")
        if fmt_name == "iterative_reader_step":
            self.stage2_requests.append(request)
            payload = self._stage2_fn(request)
        else:
            self.extract_requests.append(request)
            payload = self._extract_fn(request)
        text = json.dumps(payload, ensure_ascii=False)
        return SimpleNamespace(
            output=[SimpleNamespace(content=[SimpleNamespace(type="output_text", text=text)])],
            output_text=text,
            usage=SimpleNamespace(
                input_tokens=300,
                output_tokens=60,
                input_tokens_details=SimpleNamespace(cached_tokens=50),
            ),
        )


def _preds(values: dict[str, float | None], body: dict) -> list[dict]:
    out = []
    for q in body["questions"]:
        name = q["name"]
        val = values.get(name, 0.0)
        if val is None:
            out.append({"type": "refusal", "name": name})
        else:
            out.append({"type": "predicate", "name": name, "probability": val})
    return out


def _base_config(personas, concepts=None, **extra):
    filled = [{"load_ceiling": 3, "informativeness_floor": 0, **p} for p in personas]
    overrides = {
        "lang": "en",
        "concepts": concepts or {},
        "personas": filled,
        "llm": {"backend": "openai"},
        **extra,
    }
    return load_config(overrides=overrides)


def test_default_decider_is_luna_and_code_fallback_works(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    cfg = load_config()
    assert cfg.decider == "luna"
    assert not cfg.decider_explicit
    _, dec = build_backends(cfg)
    assert isinstance(dec, LunaDecider)

    cfg_code = load_config(overrides={"decider": "code"})
    assert cfg_code.decider == "code"
    assert cfg_code.decider_explicit
    _, dec_code = build_backends(cfg_code)
    assert isinstance(dec_code, RuleDecider)

    with pytest.raises(ConfigError, match="decider must be one of luna, code"):
        load_config(overrides={"decider": "unknown"})


def test_prefix_isolation_never_leaks_future_sentences(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "First sentence opens the guide.\n\n"
        "Second sentence mentions a sprocket.\n\n"
        "FUTURE_SECRET_TOKEN is defined only here.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "New mechanic",
            "goal": "Follow the repair guide",
            "overlay": {"sprocket": 0},
        }
    ]
    cfg = _base_config(personas, concepts={"sprocket": "sprocket"})

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {
                    "genuine_blocker": 0.85,
                    "not_already_covered": 0.90,
                    "not_resolved_immediately": 0.90,
                },
                body,
            )
        # Stage 1 MUST never see future sentences
        if "First sentence" in inp["current_sentence"] or "sprocket" in inp["current_sentence"]:
            assert "FUTURE_SECRET_TOKEN" not in body["input"]
        return _preds({"LOD003": 0.90 if "sprocket" in inp["current_sentence"] else 0.05}, body)

    def stage2_fn(req):
        user = json.loads(req["input"][1]["content"])
        if "sprocket" in user["current_sentence"]:
            assert "FUTURE_SECRET_TOKEN" not in req["input"][1]["content"]
            return {
                "rule": "LOD003",
                "quote": "sprocket",
                "reason": "Reader does not know what a sprocket is.",
                "edit": "Add a brief parenthetical definition of sprocket.",
                "taught_terms": [],
                "addressed_misconceptions": [],
            }
        return {
            "rule": "none",
            "quote": "",
            "reason": "",
            "edit": "",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("guide.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 1
    diag = result.diagnostics[0]
    assert diag.rule_id == "LOD003"
    assert diag.line == 3
    assert diag.metrics["evidence"]["novice"][0]["quote"] == "sprocket"
    assert diag.metrics["evidence"]["novice"][0]["edit"]
    assert "Edit:" in diag.message


def test_explicit_overlay_precedence_zero_triggers_and_known_blocks(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = "Adjust the bezel before reading the vernier.\n"
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Trainee",
            "goal": "Take a reading",
            "overlay": {"vernier": 0, "bezel": 2},
        }
    ]
    cfg = _base_config(personas, concepts={"vernier": "vernier", "bezel": "bezel"})

    # Stage 1 returns low probabilities (0.10), yet explicit overlay=0 must still trigger Stage 2.
    seen_stage2 = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {"genuine_blocker": 0.80, "not_already_covered": 0.90},
                body,
            )
        return _preds({"LOD003": 0.10, "LOD002": 0.05, "stumble": 0.10}, body)

    def stage2_fn(req):
        seen_stage2.append(json.loads(req["input"][1]["content"]))
        # Even if model mistakenly flags explicit-known 'bezel', code guard must reject it!
        return {
            "rule": "LOD003",
            "quote": "bezel",
            "reason": "Unknown term",
            "edit": "Define bezel.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("gauge.md", text, "md"), cfg, extractor)
    assert len(seen_stage2) == 1
    assert "vernier" in seen_stage2[0]["reader"]["explicit_unknown"]
    assert "bezel" in seen_stage2[0]["reader"]["explicit_known"]
    # Explicit overlay >= 2 guard blocked the bogus LOD003 on 'bezel'
    assert result.diagnostics == []


def test_unanchored_quote_is_rejected_and_code_block_quote_accepted(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "Run the calibration command.\n\n"
        "```sh\ncalibrate --zero-offset\n```\n\n"
        "Wait for the green light.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "New operator",
            "goal": "Calibrate the sensor",
        }
    ]
    cfg = _base_config(personas)

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {
                    "genuine_blocker": 0.80,
                    "not_already_covered": 0.80,
                    "not_resolved_immediately": 0.90,
                },
                body,
            )
        return _preds({"LOD003": 0.90}, body)

    def stage2_fn(req):
        user = json.loads(req["input"][1]["content"])
        if "calibration" in user["current_sentence"]:
            # Hallucinated quote not in sentence -> must be rejected
            return {
                "rule": "LOD003",
                "quote": "nonexistent_term_xyz",
                "reason": "Bogus quote",
                "edit": "Define it.",
                "taught_terms": [],
                "addressed_misconceptions": [],
            }
        # Verbatim quote from preceding code block -> accepted!
        return {
            "rule": "LOD003",
            "quote": "--zero-offset",
            "reason": "Flag in the command is unexplained.",
            "edit": "Explain what --zero-offset does.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("cal.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 1
    assert result.diagnostics[0].metrics["sentence"] == "s2"
    assert result.diagnostics[0].metrics["evidence"]["novice"][0]["quote"] == "--zero-offset"


def test_stage3_cataphora_and_refusal_withdraw_cleanly(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "Inspect the baffle first.\n\n"
        "A baffle is a thin plate that redirects fluid.\n\n"
        "Check the gasket too.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Beginner",
            "goal": "Inspect the valve",
        }
    ]
    cfg = _base_config(personas)

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            q = inp["candidate_finding"]["quote"]
            if q == "baffle":
                # Cataphora: next sentence defines baffle!
                return _preds(
                    {
                        "genuine_blocker": 0.80,
                        "not_already_covered": 0.90,
                        "not_resolved_immediately": 0.05,
                    },
                    body,
                )
            # Decisions refusal -> must abstain cleanly
            return _preds(
                {"genuine_blocker": None, "not_already_covered": 0.90},
                body,
            )
        cur = inp["current_sentence"]
        return _preds(
            {"LOD003": 0.95 if ("baffle first" in cur or "gasket" in cur) else 0.05}, body
        )

    def stage2_fn(req):
        cur = json.loads(req["input"][1]["content"])["current_sentence"]
        term = "baffle" if "baffle" in cur else "gasket"
        return {
            "rule": "LOD003",
            "quote": term,
            "reason": f"Undefined {term}.",
            "edit": f"Define {term}.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("valve.md", text, "md"), cfg, extractor)
    assert result.diagnostics == []
    assert result.analysis.steps[0].personas[0].decision.withdrawn["LOD003"] == ["s2", "s3"]
    assert result.analysis.steps[2].personas[0].decision.withdrawn["LOD003"] == ["refusal"]


def test_cache_record_and_offline_replay_roundtrip(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache1"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    doc = tmp_path / "note.md"
    doc.write_text("Tighten the collet before starting the spindle.\n", encoding="utf-8")
    cfg_path = tmp_path / "brainlint.yaml"
    cfg_path.write_text(
        "lang: en\n"
        "decider: luna\n"
        "personas:\n"
        "  - id: novice\n"
        "    audience: primary\n"
        "    stereotype: Woodworker using a router for the first time\n"
        "    goal: Mount a router bit safely\n"
        "    load_ceiling: 3\n"
        "    informativeness_floor: 0\n",
        encoding="utf-8",
    )

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds({"genuine_blocker": 0.85, "not_already_covered": 0.95}, body)
        return _preds({"LOD003": 0.92}, body)

    def stage2_fn(req):
        return {
            "rule": "LOD003",
            "quote": "collet",
            "reason": "A first-time user does not know what a collet is.",
            "edit": "Briefly explain that the collet is the clamping sleeve holding the bit.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    import brainlint.llm as llm_mod

    monkeypatch.setattr(
        llm_mod, "make_openai_client", lambda llm_cfg, client=None: client or _client
    )
    _client = client

    rec_path = tmp_path / "recording.json"
    code = cli.main(
        [
            "check",
            str(doc),
            "--config",
            str(cfg_path),
            "--record",
            str(rec_path),
            "--format",
            "json",
        ]
    )
    assert code == 1
    assert len(client.decisions_requests) == 2  # Stage 1 + Stage 3
    assert len(client.stage2_requests) == 1
    recorded = json.loads(rec_path.read_text(encoding="utf-8"))
    assert recorded["recorded_with"]["decider"] == "luna"
    assert len(recorded["goal_responses"]) == 2
    assert len(recorded["reader_decisions"]) == 1

    # 1. Second run under BRAINLINT_OFFLINE=1 hits disk cache with ZERO new API calls
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    code_cached = cli.main(["check", str(doc), "--config", str(cfg_path), "--format", "json"])
    assert code_cached == 1
    assert len(client.decisions_requests) == 2
    assert len(client.stage2_requests) == 1

    # 2. Replay with EMPTY cache dir replays 100% offline from recording.json!
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "empty-cache"))
    code_replay = cli.main(
        [
            "check",
            str(doc),
            "--config",
            str(cfg_path),
            "--backend",
            "replay",
            "--fixtures",
            str(rec_path),
            "--decider",
            "luna",
            "--format",
            "json",
        ]
    )
    assert code_replay == 1

    # 3. Legacy fixture without luna recordings rejects explicit --decider luna
    legacy_path = tmp_path / "legacy.json"
    legacy_path.write_text(json.dumps({"extractions": recorded["extractions"]}), encoding="utf-8")
    with pytest.raises(BackendError, match="no recorded luna decisions"):
        build_backends(
            load_config(
                str(cfg_path),
                overrides={
                    "decider": "luna",
                    "llm": {"backend": "replay", "fixtures": str(legacy_path)},
                },
            )
        )


def test_addressed_misconception_is_removed_for_later_steps(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "The slowdown is not caused by the wall charger overheating.\n\n"
        "Current drops gradually near full charge.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "New EV driver",
            "goal": "Plan stops",
            "misconceptions": [
                {
                    "id": "overheat",
                    "text": "Charging slows down because the wall charger overheats.",
                }
            ],
        }
    ]
    cfg = _base_config(personas)
    s1_mis_seen = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds({"genuine_blocker": 0.9, "not_already_covered": 0.9}, body)
        s1_mis_seen.append(
            (inp["current_sentence"], [m["id"] for m in inp["reader"]["active_misconceptions"]])
        )
        # 0.50 triggers MIS001 sensitive threshold (0.45) even though < 0.70!
        return _preds({"MIS001": 0.50, "LOD003": 0.05, "LOD002": 0.05}, body)

    def stage2_fn(req):
        return {
            "rule": "none",
            "quote": "",
            "reason": "",
            "edit": "",
            "taught_terms": [],
            "addressed_misconceptions": ["overheat"],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("ev.md", text, "md"), cfg, extractor)
    assert result.diagnostics == []
    assert s1_mis_seen[0][1] == ["overheat"]
    assert s1_mis_seen[1][1] == []


def test_lod003_deduplicated_within_section(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = "Tighten the collet carefully.\n\nInspect the collet again after one minute.\n"
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Beginner",
            "goal": "Set up the tool",
        }
    ]
    cfg = _base_config(personas)

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {
                    "genuine_blocker": 0.85,
                    "not_already_covered": 0.90,
                    "not_resolved_immediately": 0.95,
                },
                body,
            )
        return _preds({"LOD003": 0.95}, body)

    def stage2_fn(req):
        return {
            "rule": "LOD003",
            "quote": "collet",
            "reason": "Undefined term collet.",
            "edit": "Define collet.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("tool.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 1
    assert result.diagnostics[0].metrics["sentence"] == "s1"


def test_null_extractor_skips_layer1_for_default_luna_cli(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    from brainlint.backends import NullExtractor

    cfg = load_config()
    ext_fast, dec_fast = build_backends(cfg, need_extraction=False)
    assert isinstance(ext_fast, NullExtractor)
    assert isinstance(dec_fast, LunaDecider)

    doc = tmp_path / "fast.md"
    doc.write_text("Tighten the collet before starting the spindle.\n", encoding="utf-8")
    cfg_path = tmp_path / "brainlint.yaml"
    cfg_path.write_text(
        "lang: en\ndecider: luna\npersonas:\n"
        "  - id: novice\n    audience: primary\n"
        "    stereotype: Beginner\n    goal: Mount bit\n"
        "    load_ceiling: 3\n    informativeness_floor: 0\n",
        encoding="utf-8",
    )
    client = FakeLunaClient(
        decisions_fn=lambda b: _preds({"LOD003": 0.10, "LOD002": 0.10, "stumble": 0.10}, b),
        stage2_fn=lambda r: {"rule": "none", "quote": "", "reason": "", "edit": ""},
    )
    import brainlint.llm as llm_mod

    monkeypatch.setattr(llm_mod, "make_openai_client", lambda llm_cfg, client=None: client or _c)
    _c = client
    code = cli.main(["check", str(doc), "--config", str(cfg_path), "--format", "json"])
    assert code == 0
    # Zero Layer 1 extraction calls made!
    assert len(client.extract_requests) == 0
    assert len(client.decisions_requests) == 1


def test_misconception_enum_and_failure_aware_state(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = "The rotor uses a spline.\n\nNext align the spline carefully.\n"
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "New technician",
            "goal": "Assemble the shaft",
            "misconceptions": [{"id": "glue_holds", "text": "The rotor is held by glue."}],
        }
    ]
    cfg = _base_config(personas)
    schemas_seen = []
    s1_payloads = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {
                    "genuine_blocker": 0.85,
                    "not_already_covered": 0.90,
                    "not_resolved_immediately": 0.90,
                },
                body,
            )
        s1_payloads.append(inp)
        return _preds({"LOD003": 0.95}, body)

    def stage2_fn(req):
        schemas_seen.append(req["text"]["format"]["schema"])
        cur = json.loads(req["input"][1]["content"])["current_sentence"]
        if "uses a spline" in cur:
            return {
                "rule": "LOD003",
                "quote": "spline",
                "reason": "Undefined term spline.",
                "edit": "Define spline.",
                # Model tries to claim spline was taught even though step broke
                "taught_terms": ["spline"],
                "addressed_misconceptions": [],
            }
        return {
            "rule": "none",
            "quote": "",
            "reason": "",
            "edit": "",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("shaft.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 1
    # Explicit enum on addressed_misconceptions
    assert schemas_seen[0]["properties"]["addressed_misconceptions"]["items"]["enum"] == [
        "glue_holds"
    ]
    # Failure-aware state: broken s1 did not add 'spline' to taught_so_far and recorded stumble
    assert "spline" not in s1_payloads[1]["taught_so_far"]
    assert s1_payloads[1]["recent_stumbles"] == [
        {"sentence": "s1", "rule": "LOD003", "quote": "spline"}
    ]


def test_stage2_malformed_json_retries_once_and_abstains(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = "Tighten the collet.\n"
    personas = [
        {"id": "novice", "audience": "primary", "stereotype": "Beginner", "goal": "Mount bit"}
    ]
    cfg = _base_config(personas)
    attempts = 0

    class BrokenStage2Client(FakeLunaClient):
        def create(self, **request):
            nonlocal attempts
            fmt_name = request.get("text", {}).get("format", {}).get("name")
            if fmt_name == "iterative_reader_step":
                attempts += 1
                return SimpleNamespace(
                    output=[],
                    output_text="{not valid json",
                    usage=SimpleNamespace(
                        input_tokens=100,
                        output_tokens=10,
                        input_tokens_details=SimpleNamespace(cached_tokens=0),
                    ),
                )
            return super().create(**request)

    client = BrokenStage2Client(
        decisions_fn=lambda b: _preds({"LOD003": 0.95}, b),
        stage2_fn=lambda r: {},
    )
    extractor = make_openai_extractor(cfg.llm, client=client)
    decider = LunaDecider(cfg, client=client)
    result = lint(make_source("bad.md", text, "md"), cfg, extractor, decider)
    assert attempts == 2
    assert decider.abstentions == 1
    assert result.diagnostics == []


def test_multi_persona_batch_and_stage3_parallel_deterministic(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = "Tighten the collet.\n\nCheck the runout.\n"
    personas = [
        {"id": "novice", "audience": "primary", "stereotype": "Beginner", "goal": "Use router"},
        {"id": "target", "audience": "secondary", "stereotype": "Hobbyist", "goal": "Use router"},
        {"id": "expert", "audience": "secondary", "stereotype": "Machinist", "goal": "Check log"},
    ]
    cfg = _base_config(personas)

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {
                    "genuine_blocker": 0.9,
                    "not_already_covered": 0.9,
                    "not_resolved_immediately": 0.9,
                },
                body,
            )
        is_expert = "Machinist" in inp["reader"]["stereotype"]
        return _preds({"LOD003": 0.05 if is_expert else 0.95}, body)

    def stage2_fn(req):
        cur = json.loads(req["input"][1]["content"])["current_sentence"]
        term = "collet" if "collet" in cur else "runout"
        return {
            "rule": "LOD003",
            "quote": term,
            "reason": f"Undefined {term}.",
            "edit": f"Define {term}.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("multi.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 2
    assert [d.metrics["personas"] for d in result.diagnostics] == [
        ["novice", "target"],
        ["novice", "target"],
    ]


def test_lod002_unsound_edit_withdrawn_by_stage3_soundness_gate(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "Glass windows thicken at the bottom over centuries because glass flows slowly.\n\n"
        "Because pressure drops at altitude, pasta needs longer simmering.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Curious reader",
            "goal": "Understand",
        }
    ]
    cfg = _base_config(personas)

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            q = inp["candidate_finding"]["quote"]
            if "Glass" in q:
                # Unsound edit asking author to justify a false physical premise
                return _preds(
                    {
                        "genuine_blocker": 0.70,
                        "not_already_covered": 0.80,
                        "not_resolved_immediately": 0.95,
                        "edit_logically_sound": 0.12,
                    },
                    body,
                )
            return _preds(
                {
                    "genuine_blocker": 0.80,
                    "not_already_covered": 0.90,
                    "edit_logically_sound": 0.92,
                },
                body,
            )
        return _preds({"LOD002": 0.90}, body)

    def stage2_fn(req):
        cur = json.loads(req["input"][1]["content"])["current_sentence"]
        if "Glass" in cur:
            return {
                "rule": "LOD002",
                "quote": "Glass windows thicken",
                "reason": "Explain why glass flows like a liquid over centuries.",
                "edit": "Add proof that glass flows downward.",
                "taught_terms": [],
                "addressed_misconceptions": [],
            }
        return {
            "rule": "LOD002",
            "quote": "pasta needs longer simmering",
            "reason": "Missing bridge: lower pressure lowers the boiling point of water.",
            "edit": "State that water boils at a lower temperature when air pressure drops.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("bridges.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 1
    assert result.diagnostics[0].metrics["sentence"] == "s2"
    assert result.analysis.steps[0].personas[0].decision.withdrawn["LOD002"] == ["unsound_edit"]


def test_per_reader_qud002_and_qud003_in_luna_decider(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "Why does the queue cap retry delays?\n\n"
        "How does the worker track attempts?\n\n"
        "What happens on disk full?\n\n"
        "Which metric alerts the team?\n\n"
        "Jobs are archived after one day.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "New backend developer",
            "goal": "Understand retries",
        },
        {
            "id": "expert",
            "audience": "secondary",
            "stereotype": "Author of the queue service",
            "goal": "Skim docs",
        },
    ]
    cfg = _base_config(
        personas,
        rules={
            "QUD002": {"enabled": True},
            "QUD003": {"enabled": True, "params": {"max_open_questions": 3}},
        },
    )

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "question" in inp:
            # Per-reader (#315): novice needs answers, expert already knows them!
            is_expert = "Author" in inp["reader"]["stereotype"]
            return _preds(
                {
                    "question_needs_answer": 0.10 if is_expert else 0.90,
                    "unanswered_in_section": 0.95,
                },
                body,
            )
        return _preds({"LOD003": 0.05, "LOD002": 0.05, "stumble": 0.05}, body)

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=lambda r: {"rule": "none"})
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("queue.md", text, "md"), cfg, extractor)
    qud2 = [d for d in result.diagnostics if d.rule_id == "QUD002"]
    qud3 = [d for d in result.diagnostics if d.rule_id == "QUD003"]
    # Novice gets QUD002 for unanswered questions and QUD003 when stack hits 4; expert stays silent!
    assert len(qud2) == 4
    assert all(d.metrics["personas"] == ["novice"] for d in qud2)
    assert len(qud3) == 1
    assert qud3[0].metrics["personas"] == ["novice"]
    assert qud3[0].metrics["sentence"] == "s4"


def test_red002_uses_relevance_stage3_gate(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "Check whether the backup worker is running.\n\n"
        "Our company changed its office carpet color in 2022.\n"
    )
    personas = [
        {
            "id": "target",
            "audience": "primary",
            "stereotype": "SRE",
            "goal": "Restart stuck PostgreSQL backup",
        }
    ]
    cfg = _base_config(personas, rules={"RED002": {"enabled": True}})
    s3_question_names = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            s3_question_names.append([q["name"] for q in body["questions"]])
            return _preds({"off_goal": 0.90}, body)
        is_carpet = "carpet" in inp["current_sentence"]
        return _preds({"RED002": 0.95 if is_carpet else 0.05, "stumble": 0.05}, body)

    def stage2_fn(req):
        return {
            "rule": "RED002",
            "quote": "office carpet color",
            "reason": "Irrelevant to restarting a database backup.",
            "edit": "Remove the office carpet remark.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    extractor = make_openai_extractor(cfg.llm, client=client)
    result = lint(make_source("runbook.md", text, "md"), cfg, extractor)
    assert len(result.diagnostics) == 1
    assert result.diagnostics[0].rule_id == "RED002"
    # RED002 gate asks only off_goal (#398 split from RED001)
    assert s3_question_names == [["off_goal"]]


def test_luna_decider_is_invariant_to_layer1_extraction_state(monkeypatch, tmp_path):
    """LunaDecider must never ingest OpenAIExtractor state so --explain cannot alter verdicts."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor, ReplayExtractor, ReplayFixture
    from brainlint.goals import DecisionsBackend

    text = "The rotor uses a spline.\n\nNext align the spline carefully.\n"
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "New technician",
            "goal": "Assemble shaft",
        }
    ]
    cfg = _base_config(personas)
    payloads_null: list[dict] = []
    payloads_ext: list[dict] = []

    def make_client(sink):
        def decisions_fn(body):
            inp = json.loads(body["input"])
            if "candidate_finding" not in inp:
                sink.append(inp)
                return _preds({"LOD003": 0.90, "stumble": 0.10}, body)
            return _preds(
                {
                    "genuine_blocker": 0.90,
                    "not_already_covered": 0.90,
                    "not_resolved_immediately": 0.90,
                },
                body,
            )

        def stage2_fn(req):
            return {
                "rule": "LOD003",
                "quote": "spline",
                "reason": "Spline is undefined.",
                "edit": "Define spline.",
                "taught_terms": [],
                "addressed_misconceptions": [],
            }

        return FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)

    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache1"))
    c_null = make_client(payloads_null)
    goal_null = DecisionsBackend(cfg.llm["pricing"], client=c_null)
    res_null = lint(
        make_source("shaft.md", text, "md"),
        cfg,
        NullExtractor(client=c_null),
        LunaDecider(cfg, client=c_null, goal=goal_null),
    )

    # Layer 1 falsely claims "spline" was already introduced in sentence 1.
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache2"))
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {
                    "text": "The rotor uses a spline.",
                    "extraction": {
                        "role": "definition",
                        "introduced": [{"concept": "new:spline", "surface": "spline"}],
                    },
                },
                {"text": "Next align the spline carefully.", "extraction": {"role": "instruction"}},
            ]
        }
    )
    c_ext = make_client(payloads_ext)
    goal_ext = DecisionsBackend(cfg.llm["pricing"], client=c_ext)
    res_ext = lint(
        make_source("shaft.md", text, "md"),
        cfg,
        ReplayExtractor(fixture),
        LunaDecider(cfg, client=c_ext, goal=goal_ext),
    )

    assert payloads_null == payloads_ext
    assert [d.to_dict() for d in res_null.diagnostics] == [d.to_dict() for d in res_ext.diagnostics]


def test_luna_unified_outcomes_explain_summary_and_zero_layer1_calls(monkeypatch, tmp_path, capsys):
    """--explain, --reader-summary, and --format json all use LunaDecider state directly."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    import brainlint.llm as llm_mod

    text = (
        "How does the interlock reset?\n\n"
        "A collet is a slotted sleeve that grips the shaft.\n\n"
        "The sleeve is locked by friction, not glue.\n\n"
        "Check the runout before starting the motor.\n\n"
        "Keep the guard closed during testing.\n"
    )
    doc = tmp_path / "manual.md"
    doc.write_text(text, encoding="utf-8")
    cfg_path = tmp_path / "brainlint.yaml"
    cfg_path.write_text(
        "lang: en\n"
        "decider: luna\n"
        "concepts:\n"
        "  shaft: drive shaft\n"
        "rules:\n"
        "  QUD002:\n"
        "    enabled: true\n"
        "personas:\n"
        "  - id: novice\n"
        "    audience: primary\n"
        "    stereotype: New machinist\n"
        "    goal: Mount a bit safely\n"
        "    overlay:\n"
        "      shaft: 2\n"
        "    misconceptions:\n"
        "      - id: glue_lock\n"
        "        text: The sleeve is held with glue.\n"
        "    load_ceiling: 3\n"
        "    informativeness_floor: 0\n",
        encoding="utf-8",
    )

    def make_client():
        def decisions_fn(body):
            inp = json.loads(body["input"])
            if "question" in inp:
                return _preds({"question_needs_answer": 0.90, "unanswered_in_section": 0.90}, body)
            if "candidate_finding" in inp:
                return _preds(
                    {
                        "genuine_blocker": 0.90,
                        "not_already_covered": 0.90,
                        "not_resolved_immediately": 0.90,
                    },
                    body,
                )
            cur = inp["current_sentence"]
            if "collet" in cur or "glue" in cur:
                return _preds({"LOD003": 0.80, "MIS001": 0.80, "stumble": 0.10}, body)
            if "runout" in cur:
                return _preds({"LOD003": 0.90, "stumble": 0.10}, body)
            return _preds({"LOD003": 0.05, "LOD002": 0.05, "MIS001": 0.05, "stumble": 0.05}, body)

        def stage2_fn(req):
            cur = json.loads(req["input"][1]["content"])["current_sentence"]
            if "collet" in cur:
                return {
                    "rule": "none",
                    "quote": "",
                    "reason": "",
                    "edit": "",
                    "taught_terms": ["collet"],
                    "addressed_misconceptions": [],
                }
            if "glue" in cur:
                return {
                    "rule": "none",
                    "quote": "",
                    "reason": "",
                    "edit": "",
                    "taught_terms": [],
                    "addressed_misconceptions": ["glue_lock"],
                }
            return {
                "rule": "LOD003",
                "quote": "runout",
                "reason": "Runout is used without definition.",
                "edit": "Define runout in plain words.",
                "taught_terms": [],
                "addressed_misconceptions": [],
            }

        return FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)

    clients = []
    monkeypatch.setattr(
        llm_mod,
        "make_openai_client",
        lambda llm_cfg, client=None: client or (clients.append(make_client()) or clients[-1]),
    )

    assert cli.main(["check", str(doc), "--config", str(cfg_path), "--format", "json"]) == 1
    json_out = json.loads(capsys.readouterr().out)
    assert cli.main(["check", str(doc), "--config", str(cfg_path), "--explain"]) == 1
    explain_out = capsys.readouterr().out
    assert cli.main(["check", str(doc), "--config", str(cfg_path), "--reader-summary"]) == 1
    summary_out = capsys.readouterr().out

    # Zero Layer 1 OpenAIExtractor calls across all three modes!
    assert all(len(c.extract_requests) == 0 for c in clients)

    # JSON reader_outcomes reflects LunaDecider's actual tracked state.
    outcome = json_out["texts"][0]["summary"]["reader_outcomes"][0]
    assert outcome["state_source"] == "luna"
    assert [x["text"] for x in outcome["learned"]] == ["collet"]
    assert [x["text"] for x in outcome["addressed"]] == ["The sleeve is held with glue."]
    assert [x["text"] for x in outcome["prior"]] == ["drive shaft"]
    assert [x["text"] for x in outcome["open_questions"]] == ["How does the interlock reset?"]
    assert [e["rule"] for e in outcome["history"]] == ["LOD003"]

    # --explain reports decider: luna without fake Layer-1 0/3 load fractions.
    assert "decider: luna" in explain_out
    assert "0/3" not in explain_out
    assert "! LOD003" in explain_out

    # --reader-summary reflects Luna's learned term, addressed belief, gap, and open question.
    assert "collet" in summary_out
    assert "The sleeve is held with glue." in summary_out
    assert "Runout is used without definition." in summary_out
    assert "How does the interlock reset?" in summary_out


def test_decide_v5_mis001_gate_heard_of_only_and_lod002_screen(monkeypatch, tmp_path):
    """Verify #371 invariants: MIS001 gate + code_before, heard_of_only, LOD002 screen."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    text = (
        "```python\ndef f(x=[]):\n    return x\n```\n\nCall `f()` twice to reuse the shared list.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Developer",
            "goal": "Understand default args",
            "overlay": {"default_arg": 1},
            "misconceptions": [
                {"id": "fresh_list", "text": "Default [] makes a new list each call."}
            ],
        }
    ]
    cfg = _base_config(personas, concepts={"default_arg": "mutable default"})
    s1_seen = []
    s3_seen = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            s3_seen.append((inp, [q["name"] for q in body["questions"]]))
            return _preds({"genuine_blocker": 0.90, "not_already_addressed": 0.92}, body)
        s1_seen.append(inp)
        return _preds({"MIS001": 0.60, "LOD002": 0.55, "LOD003": 0.10, "stumble": 0.10}, body)

    def stage2_fn(req):
        return {
            "rule": "MIS001",
            "quote": "def f(x=[]):",
            "reason": "Mutable default list conflicts with reader's belief.",
            "edit": "Explain that default arguments are evaluated once at function definition.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source("defaults.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert [d.rule_id for d in res.diagnostics] == ["MIS001"]
    assert s1_seen[0]["reader"]["explicit_heard_of_only"] == ["mutable default"]
    assert "explicit_familiar" not in s1_seen[0]["reader"]
    s3_inp, s3_qnames = s3_seen[0]
    assert s3_qnames == ["genuine_blocker", "not_already_addressed"]
    assert any("def f(x=[]):" in b for b in s3_inp["code_before"])


@pytest.mark.parametrize(
    ("lang", "text", "quote", "expected_fragment"),
    [
        (
            "en",
            "Compute their harmonic mean, F1 = 2*P*R/(P+R).\n",
            "harmonic mean",
            "Define “harmonic mean” briefly in plain words",
        ),
        (
            "ru",
            "Поэтому смотрят на их гармоническое среднее, F1 = 2·P·R / (P + R).\n",
            "гармоническое среднее",
            "Кратко поясните термин «гармоническое среднее»",
        ),
    ],
)
def test_lod003_stage3_edit_alignment_corrects_misaligned_edit_without_dropping_detection(
    monkeypatch, tmp_path, lang, text, quote, expected_fragment
):
    """#374: Stage 3 checks edit_resolves_term for LOD003 and repairs misaligned edits."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / f"cache_{lang}"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend
    from brainlint.reader_decider import STAGE2_SYSTEM

    # Prompt contract explicitly requires LOD003 edits to explain the quoted term itself.
    assert "For LOD003" in STAGE2_SYSTEM
    assert "Never route around the quoted term" in STAGE2_SYSTEM

    personas = [
        {
            "id": "target",
            "audience": "primary",
            "stereotype": "Product analyst",
            "goal": "Understand classification metrics",
        }
    ]
    cfg = _base_config(personas, lang=lang)
    s3_qnames_seen = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            s3_qnames_seen.append([q["name"] for q in body["questions"]])
            # Genuine LOD003 blocker, but Stage 2 wrote a misaligned edit explaining F1 instead.
            return _preds(
                {
                    "genuine_blocker": 0.92,
                    "not_already_covered": 0.95,
                    "edit_resolves_term": 0.10,
                },
                body,
            )
        return _preds({"LOD003": 0.95, "stumble": 0.80}, body)

    def stage2_fn(req):
        return {
            "rule": "LOD003",
            "quote": quote,
            "reason": f"The term {quote} is not explained.",
            "edit": "Briefly explain that F1 combines precision and recall.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source(f"metrics_{lang}.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert len(res.diagnostics) == 1
    assert res.diagnostics[0].rule_id == "LOD003"
    assert "edit_resolves_term" in s3_qnames_seen[0]
    assert expected_fragment in res.diagnostics[0].message
    assert "F1 combines" not in res.diagnostics[0].message


def test_stage2_prompt_distinguishes_inline_role_gloss_from_bare_mention():
    """#387: Stage 2 prompt accepts inline mechanism/role glosses but keeps bare-term LOD003."""
    from brainlint.reader_decider import DECISION_PROMPT_VERSION, STAGE2_SYSTEM

    assert DECISION_PROMPT_VERSION == "decide-v7"
    assert "what the term is, what it does, or how it works" in STAGE2_SYSTEM
    assert "Do NOT treat a bare mention inside an instruction or warning" in STAGE2_SYSTEM


def test_markdown_table_cell_passes_horizontal_table_row_to_all_three_stages(monkeypatch, tmp_path):
    """#395: Markdown table cells pass horizontal table_row context to Stages 1, 2, and 3."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    text = "| Code | Meaning |\n|---|---|\n| `E42` | Socket closed before handshake finished |\n"
    personas = [
        {
            "id": "target",
            "audience": "primary",
            "stereotype": "Backend developer",
            "goal": "Look up error codes",
        }
    ]
    cfg = _base_config(personas, lang="en")
    s1_rows, s2_rows, s3_rows = [], [], []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            if "table_row" in inp:
                s3_rows.append(inp["table_row"])
            return _preds({"genuine_blocker": 0.90, "not_already_covered": 0.90}, body)
        if "table_row" in inp:
            s1_rows.append(inp["table_row"])
        if "`E42`" in inp["current_sentence"]:
            return _preds({"LOD003": 0.95, "stumble": 0.80}, body)
        return _preds({}, body)

    def stage2_fn(req):
        payload = json.loads(req["input"][1]["content"])
        if "table_row" in payload:
            s2_rows.append(payload["table_row"])
        return {
            "rule": "LOD003",
            "quote": "`E42`",
            "reason": "Error code not explained.",
            "edit": "Explain E42.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    lint(
        make_source("codes.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    expected_row = "| `E42` | Socket closed before handshake finished |"
    assert expected_row in s1_rows
    assert expected_row in s2_rows
    assert expected_row in s3_rows


def test_red001_stage3_uses_dedicated_predicates_with_section_after_sentence(monkeypatch, tmp_path):
    """#398: RED001 uses adds_no_information + deletion_loses_nothing seeing rest of section."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    text = (
        "# Setup\n\n"
        "Reference: Kitchen Sanitation Rule 4-S.\n\n"
        "Use the green board for herbs.\n\n"
        "Use the blue board for fish.\n\n"
        "Inspectors verify compliance against Rule 4-S above.\n\n"
        "# Next Section\n\n"
        "Store knives on the magnetic rail.\n"
    )
    personas = [
        {
            "id": "target",
            "audience": "primary",
            "stereotype": "Line cook",
            "goal": "Pick board color quickly",
        }
    ]
    cfg = _base_config(personas, lang="en")
    seen_s3: list[tuple[list[str], dict]] = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            qnames = [q["name"] for q in body["questions"]]
            seen_s3.append((qnames, inp))
            # Even if adds_no_information were borderline, deletion_loses_nothing blocks deletion
            return _preds({"adds_no_information": 0.15, "deletion_loses_nothing": 0.10}, body)
        if "Rule 4-S" in inp["current_sentence"] and "Reference:" in inp["current_sentence"]:
            return _preds({"RED001": 0.90, "stumble": 0.20}, body)
        return _preds({}, body)

    def stage2_fn(req):
        return {
            "rule": "RED001",
            "quote": "Reference: Kitchen Sanitation Rule 4-S.",
            "reason": "Does not help pick board color.",
            "edit": "Delete this sentence.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source("kitchen.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert res.diagnostics == []
    assert len(seen_s3) == 2
    all_qnames = [qn for qnames, _ in seen_s3 for qn in qnames]
    assert set(all_qnames) == {"adds_no_information", "deletion_loses_nothing"}
    assert "off_goal" not in all_qnames
    assert "genuine_blocker" not in all_qnames
    # Must see ALL remaining sentences in the same section, NOT the next section
    for _, s3_inp in seen_s3:
        sec_after = s3_inp["section_after_sentence"]
        assert any("Rule 4-S above" in line for line in sec_after)
        assert not any("magnetic rail" in line for line in sec_after)


def test_red002_stage3_uses_dedicated_off_goal_predicate(monkeypatch, tmp_path):
    """#398: RED002 uses its own off_goal predicate, decoupled from RED001."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    text = "History of the guild dates back to 1642.\n\nTurn the valve clockwise.\n"
    personas = [
        {
            "id": "target",
            "audience": "primary",
            "stereotype": "Operator",
            "goal": "Shut off the valve",
        }
    ]
    cfg = _base_config(personas, lang="en", rules={"RED002": {"enabled": True}})
    seen_qnames: list[list[str]] = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            seen_qnames.append([q["name"] for q in body["questions"]])
            return _preds({"off_goal": 0.90}, body)
        if "1642" in inp["current_sentence"]:
            return _preds({"RED002": 0.92}, body)
        return _preds({}, body)

    def stage2_fn(req):
        return {
            "rule": "RED002",
            "quote": "History of the guild dates back to 1642.",
            "reason": "Off goal for valve shutoff.",
            "edit": "Move history to an appendix.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source("valve.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert len(res.diagnostics) == 1
    assert res.diagnostics[0].rule_id == "RED002"
    assert seen_qnames == [["off_goal"]]


def test_lod003_contradictory_edit_falls_back_to_neutral_gloss(monkeypatch, tmp_path):
    """#405: Contradictory LOD003 edit triggers non-destructive neutral-gloss fallback."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    text = (
        "The backup daemon is strictly read-only and never modifies source files.\n\n"
        "Enable the merkle index to speed up nightly verification.\n"
    )
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Junior admin",
            "goal": "Configure nightly verification",
        }
    ]
    cfg = _base_config(personas, lang="en")
    seen_qnames: list[list[str]] = []

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            seen_qnames.append([q["name"] for q in body["questions"]])
            return _preds(
                {
                    "genuine_blocker": 0.90,
                    "not_already_covered": 0.95,
                    "edit_resolves_term": 0.92,
                    "edit_consistent_with_text": 0.02,
                },
                body,
            )
        if "merkle index" in inp["current_sentence"]:
            return _preds({"LOD003": 0.95, "stumble": 0.85}, body)
        return _preds({}, body)

    def stage2_fn(req):
        return {
            "rule": "LOD003",
            "quote": "merkle index",
            "reason": "Undefined term merkle index.",
            "edit": "Explain merkle index as a tool that overwrites corrupted source files.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source("daemon.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert len(res.diagnostics) == 1
    assert res.diagnostics[0].rule_id == "LOD003"
    assert "edit_consistent_with_text" in seen_qnames[0]
    assert "Define “merkle index” briefly in plain words" in res.diagnostics[0].message
    assert "overwrites corrupted source files" not in res.diagnostics[0].message


def test_red001_adds_no_information_hides_stage2_argument(monkeypatch, tmp_path):
    """#425: RED001 Stage 3 sends rule+quote only (no reason/edit) to adds_no_information."""
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    text = (
        "# Setup\n\nMount the valve bracket two meters above the floor.\n\nSet the dial to 4 bar.\n"
    )
    personas = [
        {
            "id": "target",
            "audience": "primary",
            "stereotype": "Technician",
            "goal": "Check target dial pressure",
        }
    ]
    cfg = _base_config(personas, lang="en")
    seen_s3: dict[str, dict] = {}

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            qnames = [q["name"] for q in body["questions"]]
            for qn in qnames:
                seen_s3[qn] = inp["candidate_finding"]
            if "adds_no_information" in qnames:
                return _preds({"adds_no_information": 0.04}, body)
            return _preds({"deletion_loses_nothing": 0.98}, body)
        if "Mount the valve bracket" in inp["current_sentence"]:
            return _preds({"RED001": 0.85, "stumble": 0.1}, body)
        return _preds({}, body)

    def stage2_fn(req):
        return {
            "rule": "RED001",
            "quote": "Mount the valve bracket two meters above the floor.",
            "reason": "Mounting height does not help check target dial pressure.",
            "edit": "Remove this sentence.",
            "taught_terms": [],
            "addressed_misconceptions": [],
        }

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source("valve.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert res.diagnostics == []
    assert set(seen_s3["adds_no_information"].keys()) == {"rule", "quote"}
    assert "reason" in seen_s3["deletion_loses_nothing"]
    assert "edit" in seen_s3["deletion_loses_nothing"]


def test_decisions_vote_k3_uses_median_probability(monkeypatch, tmp_path):
    """Arm A (#423): decisions_vote_k=3 runs k independent calls and takes the median."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.goals import DecisionsBackend

    seq = iter([0.20, 0.90, 0.40])  # median = 0.40 (< 0.70 screen threshold -> suppressed)
    calls = 0

    def decisions_fn(body):
        nonlocal calls
        calls += 1
        return _preds({"LOD003": next(seq), "stumble": 0.10}, body)

    cfg = load_config(
        overrides={
            "decider": "luna",
            "llm": {"decisions_vote_k": 3},
            "personas": [
                {
                    "id": "novice",
                    "audience": "primary",
                    "stereotype": "Beginner",
                    "goal": "Read",
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                }
            ],
        }
    )
    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=lambda _r: {"rule": "none"})
    goal = DecisionsBackend(cfg.llm["pricing"], client=client, vote_k=3)
    res = goal.answers(
        {
            "model": "gpt-6-luna",
            "input": '{"sentence": "Check the collet."}',
            "questions": [{"type": "predicate", "name": "LOD003", "instructions": "q"}],
        },
        ["LOD003"],
        "stage1 test",
    )
    assert calls == 3
    assert res["LOD003"] == 0.40


def test_stage2_vote_k3_majority_and_tie_to_none(monkeypatch, tmp_path):
    """Arm B (#423): stage2_vote_k=3 picks majority rule and resolves ties to 'none'."""
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    from brainlint.backends import NullExtractor
    from brainlint.goals import DecisionsBackend

    text = "Tighten the collet.\n\nAdjust the gib.\n"
    personas = [
        {
            "id": "novice",
            "audience": "primary",
            "stereotype": "Beginner",
            "goal": "Use machine",
            "load_ceiling": 3,
            "informativeness_floor": 0,
        }
    ]
    cfg = load_config(
        overrides={
            "decider": "luna",
            "llm": {"stage2_vote_k": 3},
            "personas": personas,
        }
    )
    # s1 ("collet"): 2x LOD003, 1x none -> majority LOD003 wins!
    # s2 ("gib"): 1x LOD003, 1x REF001, 1x none -> 3-way tie resolves to none!
    s1_votes = iter(
        [
            {
                "rule": "none",
                "quote": "",
                "reason": "",
                "edit": "",
                "taught_terms": [],
                "addressed_misconceptions": [],
            },
            {
                "rule": "LOD003",
                "quote": "collet",
                "reason": "Undefined",
                "edit": "Define collet",
                "taught_terms": [],
                "addressed_misconceptions": [],
            },
            {
                "rule": "LOD003",
                "quote": "collet",
                "reason": "Undefined",
                "edit": "Define collet",
                "taught_terms": [],
                "addressed_misconceptions": [],
            },
        ]
    )
    s2_votes = iter(
        [
            {
                "rule": "LOD003",
                "quote": "gib",
                "reason": "Undefined",
                "edit": "Define gib",
                "taught_terms": [],
                "addressed_misconceptions": [],
            },
            {
                "rule": "REF001",
                "quote": "the gib",
                "reason": "Dangling",
                "edit": "Name gib",
                "taught_terms": [],
                "addressed_misconceptions": [],
            },
            {
                "rule": "none",
                "quote": "",
                "reason": "",
                "edit": "",
                "taught_terms": [],
                "addressed_misconceptions": [],
            },
        ]
    )

    def decisions_fn(body):
        inp = json.loads(body["input"])
        if "candidate_finding" in inp:
            return _preds(
                {
                    "genuine_blocker": 0.90,
                    "not_already_covered": 0.90,
                    "not_resolved_immediately": 0.90,
                    "edit_resolves_term": 0.90,
                    "edit_consistent_with_text": 0.95,
                },
                body,
            )
        return _preds({"LOD003": 0.95, "stumble": 0.10}, body)

    def stage2_fn(req):
        cur = json.loads(req["input"][1]["content"])["current_sentence"]
        return next(s1_votes if "collet" in cur else s2_votes)

    client = FakeLunaClient(decisions_fn=decisions_fn, stage2_fn=stage2_fn)
    goal = DecisionsBackend(cfg.llm["pricing"], client=client)
    res = lint(
        make_source("shop.md", text, "markdown"),
        cfg,
        NullExtractor(client=client),
        LunaDecider(cfg, client=client, goal=goal),
    )
    assert len(res.diagnostics) == 1
    assert res.diagnostics[0].rule_id == "LOD003"
    assert res.diagnostics[0].metrics["sentence"] == "s1"
