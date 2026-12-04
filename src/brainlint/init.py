"""Interactive creation of a reader configuration."""

import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from brainlint.canonical import snake_id
from brainlint.config import ConfigError, load_config

CONFIG_NAME = "brainlint.yaml"


def _concepts(answer: str) -> dict[str, str]:
    concepts = {}
    seen = set()
    for item in re.split("[,;]", answer):
        label = item.strip()
        if not label or label.casefold() in seen:
            continue
        seen.add(label.casefold())
        base = snake_id(label)
        concept = base
        suffix = 2
        while concept in concepts:
            concept = f"{base}_{suffix}"
            suffix += 1
        concepts[concept] = label
    return concepts


def initialize() -> None:
    path = Path(CONFIG_NAME)
    if os.path.lexists(path):
        raise ConfigError(f"{path} already exists")
    while True:
        lang = input("Language / Язык (en/ru) [en]: ").strip().lower() or "en"
        if lang in ("en", "ru"):
            break
        print("Enter en or ru / Введите en или ru.")

    reader = load_config().require_personas().primary.model_dump(mode="json")
    if lang == "ru":
        reader["stereotype"] = "Читатель без специальной подготовки"
        reader["goal"] = "Понять основные идеи статьи."
        who, why = "Для кого вы пишете?", "Что читатель хочет понять?"
        familiar = "Знакомые понятия через запятую (Enter — пропустить): "
    else:
        who, why = "Who are you writing for?", "What does the reader want to understand?"
        familiar = "Familiar concepts, separated by commas (Enter for none): "
    for key, prompt in (("stereotype", who), ("goal", why)):
        reader[key] = input(f"{prompt} [{reader[key]}] ").strip() or reader[key]
    concepts = _concepts(input(familiar))
    reader["overlay"] = dict.fromkeys(concepts, 2)
    settings = {"lang": lang, "concepts": concepts, "personas": [reader]}
    load_config(overrides=settings)
    # Publish the complete file atomically. A concurrent init cannot replace it.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent) as tmp:
        yaml.safe_dump(settings, tmp, allow_unicode=True, sort_keys=False)
        tmp.flush()
        os.link(tmp.name, path)
    print(f"Создан {path}." if lang == "ru" else f"Created {path}.")
