"""Language profiles. Add a language by adding a profile and registering it here."""

from __future__ import annotations

from brainlint.lang.base import LanguageProfile
from brainlint.lang.en import ENGLISH
from brainlint.lang.ru import RUSSIAN

LANGUAGES: dict[str, LanguageProfile] = {p.code: p for p in (ENGLISH, RUSSIAN)}


def get_language(code: str) -> LanguageProfile:
    try:
        return LANGUAGES[code]
    except KeyError:
        known = ", ".join(sorted(LANGUAGES))
        raise ValueError(f"unsupported language {code!r} (supported: {known})") from None


def detect_language(text: str) -> str:
    """Pick ``ru`` when Cyrillic letters outnumber Latin ones, otherwise ``en``."""
    cyrillic = sum(1 for ch in text if "Ѐ" <= ch <= "ӿ")
    latin = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    return "ru" if cyrillic > latin else "en"


__all__ = ["LANGUAGES", "LanguageProfile", "detect_language", "get_language"]
