from __future__ import annotations

import pytest

from brainlint.personas import PersonaFileError, load_personas, parse_personas

VALID = {"id": "novice", "stereotype": "Beginner", "load_ceiling": 2, "informativeness_floor": 0.1}


@pytest.mark.parametrize(
    ("path", "ids"),
    [
        ("en/personas.yaml", ["novice", "target", "expert"]),
        ("ru/personas.yaml", ["novice", "expert"]),
    ],
)
def test_example_personas_load(examples, path: str, ids: list[str]) -> None:
    personas = load_personas(examples / path)
    assert [p.id for p in personas] == ids
    assert all(p.overlay for p in personas)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ([], "expected a mapping"),
        ({"personas": []}, "no personas"),
        ({"personas": [VALID, VALID]}, "duplicate persona ids: novice"),
        ({"personas": [VALID], "extra": 1}, "unknown top-level keys: extra"),
        ({"personas": [{**VALID, "overlay": {"x": 5}}]}, "persona #1"),
        ({"personas": [{**VALID, "pace": 3}]}, "persona #1"),
    ],
)
def test_invalid_persona_files(data: object, message: str) -> None:
    with pytest.raises(PersonaFileError, match=message):
        parse_personas(data)


def test_invalid_yaml(tmp_path) -> None:
    path = tmp_path / "p.yaml"
    path.write_text("personas: [", encoding="utf-8")
    with pytest.raises(PersonaFileError, match="invalid YAML"):
        load_personas(path)
