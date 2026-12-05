"""Textual evidence used to score unfamiliar terminology and concept load."""

import re

from brainlint.canonical import match_key
from brainlint.models import Reference


def _name_keys(name):
    # Index regular plural forms of configured English names as well.
    yield match_key(name)
    if re.fullmatch(r"[a-zA-Z_ -]+", name):
        if re.search(r"[^aeiou]y$", name, re.I):
            yield match_key(name[:-1] + "ies")
        elif name.lower().endswith(("s", "x", "z", "ch", "sh")):
            yield match_key(name + "es")
        else:
            yield match_key(name + "s")
    elif name.endswith("ь"):
        yield match_key(name + "ю")


class TermEvidence:
    def __init__(self, vocabulary):
        self.term_names = {
            term.id: {
                key
                for name in (term.id, term.label, *term.aliases)
                if name
                for key in _name_keys(name)
                if key
            }
            for term in vocabulary
        }

    def quote(self, ref: Reference, text: str) -> str:
        """Return the literal term supported by this used reference, or abstain."""
        if not ref.surface:
            return ""
        match = re.search(
            r"(?<!\w)" + re.escape(" ".join(ref.surface.split())) + r"(?!\w)", text, re.I
        )
        if not match:
            return ""
        surface = match[0]
        key = match_key(surface)
        if not key:
            return ""
        if key in self.term_names.get(ref.concept, ()):
            return surface

        if not ref.named:
            return ""

        # A more specific term can extend a configured name.
        if any(
            key.endswith(" " + name) and match_key(ref.concept).endswith(" " + name)
            for names in self.term_names.values()
            for name in names
            if name
        ):
            return surface

        # Legacy extractions have no separate terminology annotation. Look for
        # notation in the named surface, or a local phrase explicitly naming a term.
        # An initialism used as a technical modifier.
        if re.fullmatch(r"[A-ZА-ЯЁ]{2,}-[^\W\d_]+(?: [\w-]+){0,3}", surface) and (
            key == match_key(ref.concept.removeprefix("new:"))
        ):
            return surface
        if re.fullmatch(r"(?:a |an |the )?`[\w.:-]+(?:\(\))?`(?: [\w-]+)?", surface, re.I):
            return surface
        if re.fullmatch(r"[\w.]+\(\)|[a-zA-Z]+_[a-zA-Z_0-9]+", surface):
            return surface
        if (
            re.fullmatch(r"[\w.:-]+(?:\(\))?", surface)
            and text[match.start() - 1 : match.start()] == "`"
            and text[match.end() :].startswith("`")
        ):
            return surface
        # Quotation marks can explicitly name a single identifier. Require the
        # extractor to name the same concept and both delimiters to be present.
        if (
            surface.isidentifier()
            and key == match_key(ref.concept.removeprefix("new:"))
            and (text[match.start() - 1 : match.start()], text[match.end() : match.end() + 1])
            in {("«", "»"), ("“", "”"), ('"', '"')}
        ):
            return surface
        return ""

    def loaded_refs(self, sentence, extraction, state):
        """Distinct concepts that require learning or reactivation at this step."""
        refs = {}
        for ref in extraction.introduced:
            refs.setdefault(ref.concept, ref)
        for ref in extraction.used:
            prior = state.concepts.get(ref.concept)
            if (
                ref.concept in self.term_names
                or (prior and prior.taught)
                or self.quote(ref, sentence.text)
            ):
                refs.setdefault(ref.concept, ref)
        loaded = [
            ref for cid, ref in refs.items() if state.level(cid) < 2 or state.concepts[cid].cold
        ]
        # Collapse an explicit local expansion without changing future reader state.
        groups = {}
        for match in re.finditer(
            r"(?:[`‘“'«\"])([\w-]+)[`’”'»\"]\s+"
            r"(?:is short for|stands for|means|означает|расшифровывается как)\s+"
            r"[`‘“'«\"]([^\n`’”'»\"]+)[`’”'»\"]",
            sentence.text,
            re.I,
        ):
            short, expansion = (part.casefold() for part in match.groups())
            groups[short] = groups[expansion] = short
        if not groups:
            return loaded
        distinct = {}
        for ref in loaded:
            name = ref.surface.strip("`‘’“”«»'\" ").casefold()
            key = groups.get(name) if ref.named else None
            distinct.setdefault(("alias", key) if key else ("concept", ref.concept), ref)
        return list(distinct.values())
