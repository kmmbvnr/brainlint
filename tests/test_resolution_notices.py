import json

import pytest

from brainlint import cli, llm
from brainlint.config import ConfigError, load_config
from tests.test_reader_decider import FakeLunaClient, _preds


def check(
    monkeypatch,
    tmp_path,
    capsys,
    *,
    rule="LOD003",
    suffix=".",
    enabled=True,
    changes=None,
    lang="en",
):
    changes = changes or {}
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-used")
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    start = "Choose the amber lot" if lang == "en" else "Выберите янтарную партию"
    doc = tmp_path / "guide.md"
    text = (
        "An amber lot contains peaches."
        if lang == "en"
        else "В ящиках лежат фрукты.\nЯнтарной называют партию персиков."
    )
    doc.write_text(start + suffix + ("\n\n" if suffix == ":" else "\n") + text + "\n")
    cfg = tmp_path / "cfg.yaml"
    cfg.write_text(
        json.dumps(
            dict(
                lang=lang,
                llm=dict(resolution_notices=enabled),
                personas=[
                    dict(
                        id="new",
                        audience="primary",
                        stereotype="Beginner",
                        goal="Sort fruit",
                        load_ceiling=3,
                        informativeness_floor=0,
                    )
                ],
            )
        )
    )

    def answers(body):
        p = json.loads(body["input"])
        values = {rule: float(p["current_sentence"].startswith(start))}
        values.update(
            genuine_blocker=0.9,
            not_already_covered=0.91,
            not_resolved_immediately=0.07,
            edit_logically_sound=0.95,
            edit_resolves_term=0.95,
            edit_consistent_with_text=0.95,
            interrupts=0.9,
            first=float(lang == "en"),
            second=float(lang == "ru"),
            movable=0.95,
        )
        return _preds(dict(values, **changes), body)

    client = FakeLunaClient(
        decisions_fn=answers,
        stage2_fn=lambda _: dict(
            rule=rule,
            quote=start,
            reason="Meaning missing",
            edit="Do not copy this",
            taught_terms=[],
            addressed_misconceptions=[],
        ),
    )
    monkeypatch.setattr(llm, "make_openai_client", lambda *_a, **_k: client)
    rec = tmp_path / "rec.json"
    args = ["check", str(doc), "--config", str(cfg), "--format", "json"]
    code = cli.main([*args, "--record", str(rec)])
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    assert cli.main([*args, "--backend", "replay", "--fixtures", str(rec)]) == 0
    assert json.loads(capsys.readouterr().out)["diagnostics"] == data["diagnostics"]
    return data, client


@pytest.mark.parametrize("lang", ["en", "ru"])
@pytest.mark.parametrize("rule", ["LOD002", "LOD003", "REF001"])
def test_optional_notice(monkeypatch, tmp_path, capsys, lang, rule):
    data, _ = check(monkeypatch, tmp_path, capsys, rule=rule, lang=lang)
    (d,) = data["diagnostics"]
    assert d["severity"] == "info" and d["rule_id"] == rule and d["line"] == 1
    assert d["metrics"]["resolution_line"] == (2 if lang == "en" else 3)
    assert d["metrics"]["edit"] and "Do not copy" not in d["message"]


@pytest.mark.parametrize(
    "kw",
    [
        dict(enabled=False),
        dict(suffix="?"),
        dict(suffix=":"),
        dict(changes=dict(genuine_blocker=0.2)),
        dict(changes=dict(not_already_covered=None)),
        dict(changes=dict(edit_resolves_term=0.1)),
        dict(changes=dict(edit_consistent_with_text=0.1)),
        dict(rule="LOD002", changes=dict(edit_logically_sound=0.2)),
        dict(changes=dict(interrupts=0.2)),
        dict(changes=dict(second=0.9)),
        dict(changes=dict(first=None)),
    ],
)
def test_no_pause(monkeypatch, tmp_path, capsys, kw):
    data, client = check(monkeypatch, tmp_path, capsys, **kw)
    assert data["diagnostics"] == []
    if not kw.get("enabled", True):
        assert len(client.decisions_requests) == 3


def test_no_move(monkeypatch, tmp_path, capsys):
    data, _ = check(monkeypatch, tmp_path, capsys, changes=dict(movable=None))
    assert data["diagnostics"][0]["metrics"]["edit"] == ""


def test_default_off():
    assert load_config().llm["resolution_notices"] is False
    with pytest.raises(ConfigError):
        load_config(overrides={"llm": {"resolution_notices": "false"}})
