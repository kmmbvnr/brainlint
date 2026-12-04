"""Load reader personas from YAML. See ``examples/README.md`` for the format."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from brainlint.model import Persona


class PersonaFileError(ValueError):
    pass


def parse_personas(data: object, source: str = "<personas>") -> list[Persona]:
    if not isinstance(data, dict) or not isinstance(data.get("personas"), list):
        raise PersonaFileError(f"{source}: expected a mapping with a 'personas' list")
    unknown = set(data) - {"personas", "language", "description"}
    if unknown:
        raise PersonaFileError(f"{source}: unknown top-level keys: {', '.join(sorted(unknown))}")
    personas: list[Persona] = []
    for index, item in enumerate(data["personas"]):
        try:
            personas.append(Persona.model_validate(item))
        except ValidationError as error:
            raise PersonaFileError(f"{source}: persona #{index + 1}: {error}") from None
    if not personas:
        raise PersonaFileError(f"{source}: no personas defined")
    ids = [p.id for p in personas]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise PersonaFileError(f"{source}: duplicate persona ids: {', '.join(duplicates)}")
    return personas


def load_personas(path: str | Path) -> list[Persona]:
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise PersonaFileError(f"{path}: invalid YAML: {error}") from None
    return parse_personas(data, str(path))
