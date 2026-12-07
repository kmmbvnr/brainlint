"""Offline unit tests for experimental reader-verified shortening (#401)."""

from __future__ import annotations

import json
from types import SimpleNamespace

from brainlint import cli
from brainlint.config import load_config
from brainlint.shorten import (
    ShortenVerifier,
    format_shorten_json,
    format_shorten_text,
    mark_dependent_candidates,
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


def test_layer1_marks_anaphor_and_unique_lexical_chain_en_and_ru():
    en_text = (
        "# Setup\n\n"
        "A siphon tube draws water over the rim.\n\n"
        "Fill it completely before opening the valve.\n\n"
        "Check that the siphon stays submerged.\n"
    )
    _, en_sents = split_source(make_source("en.md", en_text, "markdown"))
    marked = mark_dependent_candidates(en_sents, 0, "en")
    by_id = {s.id: tags for s, tags in marked}
    assert "anaphor" in by_id[en_sents[1].id]
    assert "lexical_chain" in by_id[en_sents[2].id]

    ru_text = (
        "# Настройка\n\n"
        "Сифонный шланг перекачивает воду через край.\n\n"
        "Сначала полностью заполните его водой.\n\n"
        "Следите, чтобы сифонный конец не выходил на воздух.\n"
    )
    _, ru_sents = split_source(make_source("ru.md", ru_text, "markdown"))
    ru_marked = mark_dependent_candidates(ru_sents, 0, "ru")
    ru_by_id = {s.id: tags for s, tags in ru_marked}
    assert "anaphor" in ru_by_id[ru_sents[1].id]
    assert "lexical_chain" in ru_by_id[ru_sents[2].id]


def test_remove_sentences_drops_emptied_section_heading():
    text = "# Part One\n\nKeep this step.\n\n# Part Two\n\nFiller only.\n"
    src = make_source("doc.md", text, "markdown")
    secs, sents = split_source(src)
    cleaned, dropped = remove_sentences_from_text(text, sents, {1}, secs)
    assert "Part One" in cleaned
    assert "Keep this step." in cleaned
    assert "Part Two" not in cleaned
    assert dropped == ["Part Two"]


def test_verifier_requires_k2_consensus_and_blocks_caveat_and_dependency():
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

    # Noisy 1-of-2 YES on filler s1 must NOT block (requires k=2 consensus).
    call_count = {"cav": 0}

    def handler(name, payload, _idx):
        if name == "shorten_dependency_check":
            if (
                "carbon cartridge" in payload["removed_sentence"]
                and "Replace it" in payload["target_sentence"]
            ):
                return {
                    "relies": True,
                    "what": "referent",
                    "reason": "'it' refers to carbon cartridge.",
                }
            return {"relies": False, "what": "none", "reason": ""}
        if name == "shorten_caveat_value_check":
            if "Good habits" in payload["removed_sentence"]:
                call_count["cav"] += 1
                return {"blocks": call_count["cav"] == 1, "kind": "needed_fact", "reason": "noisy"}
            if "cold tap water" in payload["removed_sentence"]:
                return {"blocks": True, "kind": "caveat", "reason": "Limits scope to cold water."}
            return {"blocks": False, "kind": "none", "reason": ""}
        raise AssertionError(name)

    verifier = ShortenVerifier(cfg, client=FakeShortenClient(handler), k=2)
    # s1 filler: allowed despite 1-of-2 noisy YES
    v_filler = verifier.verify_cut(text, sents, secs, 0, persona)
    assert v_filler.allowed is True
    # s2 antecedent: blocked by Layer 2a dependency on s4
    v_dep = verifier.verify_cut(text, sents, secs, 1, persona)
    assert v_dep.allowed is False
    assert v_dep.block_layer == "layer2a_dependency"
    assert v_dep.blocked_by == sents[3].id
    # s3 caveat: blocked by Layer 2b caveat check
    v_cav = verifier.verify_cut(text, sents, secs, 2, persona)
    assert v_cav.allowed is False
    assert v_cav.block_layer == "layer2b_caveat_or_value"
    assert v_cav.block_kind == "caveat"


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
        if name == "shorten_dependency_check":
            return {"relies": False, "what": "none", "reason": ""}
        if name == "shorten_caveat_value_check":
            if "12 Nm" in payload["removed_sentence"]:
                return {"blocks": True, "kind": "needed_fact", "reason": "Torque value required."}
            return {"blocks": False, "kind": "none", "reason": ""}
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
