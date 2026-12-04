"""Read persona sets: the ``personas`` and ``concepts`` keys of a brainlint config or of a QA
golden case (``tests/golden/*.yaml``), with the same loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from brainlint.models import PersonaSet


class PersonaError(ValueError):
    """The persona set is invalid."""


def _concepts(raw: Any) -> dict[str, Any]:
    """``{id: "label"}`` (golden files) or ``{id: {label, aliases}}``."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise PersonaError("concepts must be a mapping of concept id to label")
    result = {}
    for concept_id, value in raw.items():
        if isinstance(value, str):
            value = {"label": value}
        elif value is None:
            value = {}
        elif not isinstance(value, dict):
            raise PersonaError(f"concepts.{concept_id} must be a label or a mapping")
        result[concept_id] = {"id": concept_id, **value}
    return result


def _misconception_ids(personas: list[Any]) -> None:
    """Give plain-string misconceptions ids, the same id for the same text across personas."""
    used = {
        item["id"]
        for p in personas
        if isinstance(p, dict)
        for item in p.get("misconceptions") or []
        if isinstance(item, dict) and "id" in item
    }
    by_text: dict[str, str] = {}
    counter = 0
    for persona in personas:
        if not isinstance(persona, dict) or not persona.get("misconceptions"):
            continue
        items = []
        for item in persona["misconceptions"]:
            if isinstance(item, str):
                if item not in by_text:
                    counter += 1
                    while f"m{counter}" in used:
                        counter += 1
                    by_text[item] = f"m{counter}"
                    used.add(by_text[item])
                item = {"id": by_text[item], "text": item}
            items.append(item)
        persona["misconceptions"] = items


def parse_persona_set(personas: Any, concepts: Any = None) -> PersonaSet:
    if not isinstance(personas, list):
        raise PersonaError("personas must be a list")
    personas = [dict(p) if isinstance(p, dict) else p for p in personas]
    _misconception_ids(personas)
    try:
        return PersonaSet.model_validate({"concepts": _concepts(concepts), "personas": personas})
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" if e["loc"] else e["msg"]
            for e in error.errors()
        )
        raise PersonaError(problems) from None


def load_persona_set(path: str | Path) -> PersonaSet:
    """Read ``personas`` and ``concepts`` from any YAML mapping; other keys are ignored."""
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise PersonaError(f"{path}: {error.strerror}") from None
    except yaml.YAMLError as error:
        raise PersonaError(f"{path}: invalid YAML: {error}") from None
    if not isinstance(data, dict) or "personas" not in data:
        raise PersonaError(f"{path}: expected a mapping with a 'personas' list")
    try:
        return parse_persona_set(data["personas"], data.get("concepts"))
    except PersonaError as error:
        raise PersonaError(f"{path}: {error}") from None
