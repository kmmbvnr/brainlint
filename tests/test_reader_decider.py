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

    orig_make = llm_mod.make_openai_extractor
    monkeypatch.setattr(
        llm_mod, "make_openai_extractor", lambda llm_cfg: orig_make(llm_cfg, client=client)
    )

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
            return _preds({"genuine_blocker": 0.90}, body)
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
    # Relevance gate asks only genuine_blocker (not comprehension-oriented not_already_covered)
    assert s3_question_names == [["genuine_blocker"]]
