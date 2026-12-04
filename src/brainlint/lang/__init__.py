"""Language profiles. Add a language by adding a profile and registering it here."""

from __future__ import annotations

from functools import cache

from brainlint.lang.base import LanguageProfile
from brainlint.lang.en import ENGLISH
from brainlint.lang.ru import RUSSIAN

LANGUAGES: dict[str, LanguageProfile] = {p.code: p for p in (ENGLISH, RUSSIAN)}


class UnsupportedLanguageError(ValueError):
    """The requested language has no profile."""


def available_languages() -> list[str]:
    return sorted(LANGUAGES)


def get_language(code: str) -> LanguageProfile:
    try:
        return LANGUAGES[code]
    except KeyError:
        known = ", ".join(available_languages())
        raise UnsupportedLanguageError(
            f"unsupported language {code!r} (supported: {known})"
        ) from None


@cache
def splitting_profile() -> LanguageProfile:
    """Abbreviations of every language, for sentence splitting.

    The lists cannot collide (Latin and Cyrillic), so a mixed run splits every file correctly
    whatever ``lang`` says (interim, question on #3).
    """
    abbreviations = tuple(a for p in LANGUAGES.values() for a in p.no_split_abbreviations)
    return LanguageProfile(code="*", name="all", no_split_abbreviations=abbreviations)


__all__ = [
    "LANGUAGES",
    "LanguageProfile",
    "UnsupportedLanguageError",
    "available_languages",
    "get_language",
    "splitting_profile",
]
