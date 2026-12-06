"""Offline replay tests verifying default LunaDecider handles raw-prose semantic cases (#365)."""

from __future__ import annotations

from pathlib import Path

import pytest

from brainlint.backends import build_backends
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import make_source

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "luna_editorial"


@pytest.mark.parametrize(
    ("name", "lang", "persona", "text", "expect_qud002"),
    [
        (
            "en_obs_closed",
            "en",
            {
                "id": "target",
                "stereotype": "technician maintaining the intake unit",
                "goal": "Tell whether the filter is blocked during inspection",
                "audience": "primary",
                "load_ceiling": 4,
                "informativeness_floor": 0,
            },
            (
                "How can I tell the filter is blocked?\n\n"
                "The unit sits behind the intake grill.\n\n"
                "Its status panel faces the operator.\n\n"
                "Each cycle lasts forty seconds.\n\n"
                "A red indicator means the filter is blocked.\n"
            ),
            False,
        ),
        (
            "en_obs_open_definition",
            "en",
            {
                "id": "target",
                "stereotype": "technician maintaining the intake unit",
                "goal": "Tell whether the filter is blocked during inspection",
                "audience": "primary",
                "load_ceiling": 4,
                "informativeness_floor": 0,
            },
            (
                "How can I tell the filter is blocked?\n\n"
                "The unit sits behind the intake grill.\n\n"
                "Its status panel faces the operator.\n\n"
                "Each cycle lasts forty seconds.\n\n"
                "Blockage means the filter resists flow.\n"
            ),
            True,
        ),
        (
            "ru_deferred_preview",
            "ru",
            {
                "id": "target",
                "stereotype": "инженер, выполняющий осмотр медной шины",
                "goal": "Проверить состояние медной шины",
                "audience": "primary",
                "load_ceiling": 4,
                "informativeness_floor": 0,
            },
            (
                "В следующей главе мы рассмотрим другие материалы, которые проводят ток.\n\n"
                "Сейчас достаточно проверить медную шину.\n\n"
                "Снимите защитную крышку.\n\n"
                "Осмотрите контакты.\n\n"
                "Зафиксируйте крышку обратно.\n"
            ),
            False,
        ),
        (
            "en_paraphrased_heading_closed",
            "en",
            {
                "id": "target",
                "stereotype": "mechanical technician",
                "goal": "Diagnose sticking float valve",
                "audience": "primary",
                "load_ceiling": 4,
                "informativeness_floor": 0,
            },
            (
                "## Why does the float stick under load?\n\n"
                "What makes the float jam under load?\n\n"
                "Check the housing clearance first.\n\n"
                "Inspect the pivot pin for burrs.\n\n"
                "The frame bends under load and pinches the float arm.\n\n"
                "Replace the bent bracket before reassembly.\n"
            ),
            False,
        ),
    ],
)
def test_luna_decider_resolves_raw_prose_editorial_cases_offline(
    name, lang, persona, text, expect_qud002
):
    cfg = load_config(
        overrides={
            "lang": lang,
            "decider": "luna",
            "llm": {"backend": "replay", "fixtures": str(FIXTURES / f"{name}.json")},
            "rules": {"QUD002": {"enabled": True}},
            "personas": [persona],
        }
    )
    extractor, decider = build_backends(cfg)
    result = lint(make_source(f"{name}.md", text, "markdown"), cfg, extractor, decider)
    qud002 = [d for d in result.diagnostics if d.rule_id == "QUD002"]
    assert bool(qud002) is expect_qud002
