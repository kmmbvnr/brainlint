"""Language-specific knowledge used by the language-neutral splitter."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


def _abbreviation_pattern(abbreviation: str) -> re.Pattern[str]:
    """Match ``abbreviation`` at the end of a string, with or without spaces after inner dots.

    ``"т. е."`` matches ``"т. е."``, ``"т.е."`` and ``"т.  е."``, but not ``"кот. е."``.
    """
    parts = [part.strip() for part in abbreviation.split(".") if part.strip()]
    body = r"\.\s*".join(re.escape(part).replace(r"\ ", r"\s+") for part in parts)
    return re.compile(rf"(?<!\w){body}\.\Z", re.IGNORECASE)


@dataclass(frozen=True)
class LanguageProfile:
    code: str
    name: str
    no_split_abbreviations: tuple[str, ...]
    """Abbreviations ending in a dot that never end a sentence, even before a capital letter.

    Abbreviations that can end a sentence ("etc.", "и т. д.") do not belong here: the
    splitter already keeps a sentence together when the next word is lowercase.
    """
    _patterns: tuple[re.Pattern[str], ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        patterns = tuple(_abbreviation_pattern(a) for a in self.no_split_abbreviations)
        object.__setattr__(self, "_patterns", patterns)

    def ends_with_abbreviation(self, text: str) -> bool:
        """True if ``text``, which ends with a dot, ends with a no-split abbreviation."""
        tail = text[-40:]
        return any(pattern.search(tail) for pattern in self._patterns)
