"""Offline unit tests for experimental reader-verified shortening (#401, #426)."""

from __future__ import annotations

import json
from types import SimpleNamespace

from brainlint import cli
from brainlint.config import load_config
from brainlint.shorten import (
    ShortenVerifier,
    format_shorten_json,
    format_shorten_text,
    remove_sentences_from_text,
    shorten_document,
)
from brainlint.sources import make_source
from brainlint.splitter import split_source


class FakeShortenClient:
    """Offline mock for OpenAI Responses API structured JSON calls."""

    def __init__(self, handler):
        self.handler = handler
        self.calls: list[dict] = []
        self.responses = self

    def create(self, **request):
        self.calls.append(request)
        name = request["text"]["format"]["name"]
        payload = json.loads(request["input"][1]["content"])
        out = self.handler(name, payload, len(self.calls))
        return SimpleNamespace(
            output_text=json.dumps(out, ensure_ascii=False),
            usage=SimpleNamespace(
                input_tokens=200,
                output_tokens=40,
                input_tokens_details=SimpleNamespace(cached_tokens=0),
            ),
        )


def _cfg(lang: str = "en"):
    return load_config(
        overrides={
            "lang": lang,
            "personas": [
                {
                    "id": "novice",
                    "audience": "primary",
                    "stereotype": "General reader",
                    "goal": "Follow the explanation accurately",
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                }
            ],
        }
    )


def test_remove_sentences_drops_emptied_section_heading():
    text = "# Part One\n\nKeep this step.\n\n# Part Two\n\nFiller only.\n"
    src = make_source("doc.md", text, "markdown")
    secs, sents = split_source(src)
    cleaned, dropped = remove_sentences_from_text(text, sents, {1}, secs)
    assert "Part One" in cleaned
    assert "Keep this step." in cleaned
    assert "Part Two" not in cleaned
    assert dropped == ["Part Two"]


def test_comparative_verifier_refuses_on_any_unsafe_and_records_blocker():
    text = (
        "# Water Filter\n\n"
        "Good habits matter every day.\n\n"
        "The carbon cartridge traps chlorine.\n\n"
        "However, this only applies to cold tap water.\n\n"
        "Replace it every six months.\n"
    )
    src = make_source("filter.md", text, "markdown")
    cfg = _cfg("en")
    secs, sents = split_source(src)
    persona = cfg.require_personas().personas[0]

    # A single unsafe vote out of k=2 MUST refuse the cut (#426).
    call_count = {"borderline": 0}

    def handler(name, payload, _idx):
        assert name == "shorten_comparative_check"
        assert "original_text" in payload and "shortened_text" in payload
        assert "original_sentences" in payload
        rem = payload["removed_sentence"]
        if "Good habits" in rem:
            return {
                "safe": True,
                "blocking_sentence_id": "",
                "kind": "none",
                "reason": "Pure filler.",
            }
        if "carbon cartridge" in rem:
            call_count["borderline"] += 1
            # 1 of 2 returns safe=False -> must still refuse!
            if call_count["borderline"] == 1:
                return {
                    "safe": False,
                    "blocking_sentence_id": sents[3].id,
                    "kind": "dependency",
                    "reason": "'it' refers to carbon cartridge.",
                }
            return {"safe": True, "blocking_sentence_id": "", "kind": "none", "reason": "ok"}
        if "cold tap water" in rem:
            return {
                "safe": False,
                "blocking_sentence_id": "invalid_id",
                "kind": "caveat",
                "reason": "Limits scope to cold water.",
            }
        return {"safe": True, "blocking_sentence_id": "", "kind": "none", "reason": "ok"}

    verifier = ShortenVerifier(cfg, client=FakeShortenClient(handler), k=2)
    # s1 filler: 2/2 safe -> allowed
    v_filler = verifier.verify_cut(text, sents, secs, 0, persona)
    assert v_filler.allowed is True
    # s2 antecedent: 1-of-2 unsafe -> refused with blocking sentence s4
    v_dep = verifier.verify_cut(text, sents, secs, 1, persona)
    assert v_dep.allowed is False
    assert v_dep.block_layer == "comparative"
    assert v_dep.block_kind == "dependency"
    assert v_dep.blocked_by == sents[3].id
    # s3 caveat: invalid blocking_sentence_id falls back to cut sentence ID
    v_cav = verifier.verify_cut(text, sents, secs, 2, persona)
    assert v_cav.allowed is False
    assert v_cav.block_layer == "comparative"
    assert v_cav.block_kind == "caveat"
    assert v_cav.blocked_by == sents[2].id


def test_shorten_document_and_cli_never_overwrite_input(monkeypatch, tmp_path):
    text = (
        "# Guide\n\n"
        "Taking care of tools is wonderful.\n\n"
        "Tighten the bolt to 12 Nm.\n\n"
        "Store the wrench in a dry tray.\n"
    )
    doc = tmp_path / "guide.md"
    doc.write_text(text, encoding="utf-8")
    cfg_path = tmp_path / "brainlint.yaml"
    cfg_path.write_text(
        "lang: en\npersonas:\n"
        "  - id: novice\n    audience: primary\n"
        "    stereotype: Beginner\n    goal: Assemble frame\n"
        "    load_ceiling: 3\n    informativeness_floor: 0\n",
        encoding="utf-8",
    )

    def handler(name, payload, _idx):
        if name == "shorten_propose_cuts":
            return {"candidates": ["s1", "s2"]}
        if name == "shorten_comparative_check":
            if "12 Nm" in payload["removed_sentence"]:
                return {
                    "safe": False,
                    "blocking_sentence_id": "s2",
                    "kind": "needed_fact",
                    "reason": "Torque value required.",
                }
            return {
                "safe": True,
                "blocking_sentence_id": "",
                "kind": "none",
                "reason": "General framing filler.",
            }
        raise AssertionError(name)

    fake = FakeShortenClient(handler)
    import brainlint.shorten as shorten_mod

    monkeypatch.setattr(shorten_mod, "make_openai_client", lambda *_a, **_kw: fake)
    # Must refuse overwriting input file in place
    assert cli.main(["shorten", str(doc), "--config", str(cfg_path), "--out", str(doc)]) == 2
    assert doc.read_text(encoding="utf-8") == text

    out_file = tmp_path / "short.json"
    code = cli.main(
        ["shorten", str(doc), "--config", str(cfg_path), "--format", "json", "--out", str(out_file)]
    )
    assert code == 0
    assert doc.read_text(encoding="utf-8") == text
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert "Tighten the bolt to 12 Nm." in data[0]["shortened_text"]
    assert "Taking care of tools" not in data[0]["shortened_text"]
    assert len(data[0]["accepted_cuts"]) == 1
    assert len(data[0]["refused_cuts"]) == 1
    assert data[0]["refused_cuts"][0]["block_kind"] == "needed_fact"

    # Also exercise formatters directly
    res = shorten_document(make_source("guide.md", text, "markdown"), _cfg("en"), client=fake)
    assert "[ACCEPT]" in format_shorten_text(res)
    assert "[REFUSE]" in format_shorten_text(res)
    assert json.loads(format_shorten_json(res))[0]["persona_id"] == "novice"
