"""Concept canonicalisation: map the model's raw references to stable concept ids (D11).

The model is asked to use vocabulary ids, but code does not trust it: every reference is resolved
again here, in this order:

1. the id is a vocabulary id (after normalising case and separators);
2. a named surface ("the loop", "хеш-функцию") matches a vocabulary label or alias;
3. the id spelled as words matches a vocabulary label or alias ("new:hash_function" when the
   vocabulary calls it ``hashing`` with label "hash function");
4. the id or a named surface matches a concept introduced earlier in the same text;
5. otherwise it is a new concept, ``new:<id>``, registered so later mentions keep the id.

Matching is case-insensitive, ignores punctuation, quotes and leading articles, and compares
word stems, so Russian case forms match ("корзина", "корзину", "корзины").
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from brainlint.models import (
    NEW_PREFIX,
    Concept,
    Extraction,
    MisconceptionHit,
    Prerequisite,
    Question,
    Reference,
    Role,
)

_TRANSLIT = dict(
    zip(
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
        "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch _ y _ e yu ya".split(),
        strict=True,
    )
)
_ARTICLES = {"the", "a", "an", "this", "that", "these", "those"}
_RU_ENDINGS = sorted(
    "ами ями ого его ому ему ыми ими ой ей ом ем ам ям ах ях ую юю ая яя ое ее ые ие ов ев "
    "а я о е у ю ы и ь й".split(),
    key=len,
    reverse=True,
)
_EN_ENDINGS = ("es", "s")


def snake_id(text: str) -> str:
    """An ASCII snake_case id: ``"Hash Function"`` -> ``hash_function``."""
    text = "".join(_TRANSLIT.get(ch, ch) for ch in text.lower())
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    if not text:
        return "concept"
    if text[0].isdigit():
        text = "c_" + text
    return re.sub(r"_+", "_", text)


def _stem(word: str) -> str:
    if len(word) <= 3:
        return word
    endings = _RU_ENDINGS if re.search("[а-яё]", word) else _EN_ENDINGS
    for ending in endings:
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            return word[: -len(ending)]
    return word


def match_key(text: str) -> str:
    """A key that ignores case, punctuation, articles and word endings."""
    words = re.findall(r"[\wё]+", text.lower().replace("_", " "))
    words = [w for w in words if w not in _ARTICLES]
    return " ".join(_stem(w) for w in words)


def reverses_source_order(first: str, second: str) -> bool:
    """Reject an assertion made by permuting the same normalized words.

    Changing order can also be a legitimate paraphrase. This guard abstains in
    that case; preserved order alone does not establish a semantic relationship.
    """
    left = match_key(first).split()
    right = match_key(second).split()
    # A contextual preface may add words to an otherwise identical assertion.
    # Preserve every occurrence and its order when one assertion contains all
    # the words of the other. A match only rejects conflicts; it cannot prove a repair.
    short, long = (left, right) if len(left) <= len(right) else (right, left)
    if not short or Counter(short) - Counter(long):
        return False
    remaining = iter(long)
    return not all(word in remaining for word in short)


class Canonicalizer:
    """Resolves references for one text; remembers the new concepts it has seen."""

    def __init__(self, vocabulary: list[Concept] | tuple[Concept, ...] = ()) -> None:
        self.vocabulary = {c.id: c for c in vocabulary}
        self._vocab_keys: dict[str, str] = {}
        for concept in vocabulary:
            for name in (concept.id, concept.label, *concept.aliases):
                if name:
                    self._vocab_keys.setdefault(match_key(name), concept.id)
        self.new: dict[str, Concept] = {}
        self._new_keys: dict[str, str] = {}

    def new_concepts(self) -> tuple[Concept, ...]:
        return tuple(self.new.values())

    def names(self, concept: str, surface: str) -> bool | None:
        """Whether ``surface`` contains the concept's id words, label or an alias; ``None`` when
        the concept has no known names."""
        entry = self.vocabulary.get(concept) or self.new.get(concept.removeprefix(NEW_PREFIX))
        if entry is None or not surface:
            return None
        names = [match_key(n) for n in (entry.id, entry.label, *entry.aliases) if n]
        haystack = f" {match_key(surface)} "
        return any(name and f" {name} " in haystack for name in names)

    def resolve(self, concept: str, surface: str = "", named: bool = True) -> str:
        raw = concept.strip()
        raw = raw.removeprefix(NEW_PREFIX).removeprefix("new_")
        if not re.search(r"[a-zа-яё0-9]", raw, re.I):
            if not named or not re.search(r"[a-zа-яё0-9]", surface, re.I):
                raise ValueError("concept needs an identifiable id or a named surface")
            raw = surface
        cid = snake_id(raw)
        if cid in self.vocabulary:
            return cid
        surface_key = match_key(surface) if surface else ""
        if surface_key and surface_key in self._vocab_keys:
            return self._vocab_keys[surface_key]
        id_key = match_key(cid)
        if id_key in self._vocab_keys:
            return self._vocab_keys[id_key]
        if cid in self.new:
            known = cid
        elif surface_key and surface_key in self._new_keys:
            known = self._new_keys[surface_key]
        elif id_key in self._new_keys:
            known = self._new_keys[id_key]
        else:
            known = cid
            self.new[cid] = Concept(id=cid, label=surface if named else "")
            self._new_keys[id_key] = cid
        if surface_key and named:  # never learn "it" or "this mechanism" as a name
            self._new_keys.setdefault(surface_key, known)
            entry = self.new[known]
            if not entry.label:
                self.new[known] = entry.model_copy(update={"label": surface})
            elif surface not in (entry.label, *entry.aliases) and match_key(
                entry.label
            ) != match_key(surface):
                self.new[known] = entry.model_copy(update={"aliases": [*entry.aliases, surface]})
        return NEW_PREFIX + known

    def extraction(
        self,
        raw: dict[str, Any],
        *,
        sentence_id: str,
        open_questions: set[str],
        watch_list: set[str],
    ) -> Extraction:
        """Turn the model's raw JSON into a canonical :class:`Extraction`."""
        seen: set[str] = set()

        def refs(items: list[dict[str, Any]]) -> list[Reference]:
            out = []
            for item in items:
                surface = str(item.get("surface", "")).strip()
                claimed = bool(item.get("named", True))
                try:
                    cid = self.resolve(str(item.get("concept", "")), surface, claimed)
                except ValueError:
                    continue
                # D11: "named" means the name or an alias appears; code checks it when it can.
                named = self.names(cid, surface)
                named = claimed if named is None else named
                if cid in seen:
                    continue
                seen.add(cid)
                out.append(Reference(concept=cid, surface=surface, named=named))
            return out

        introduced = refs(raw.get("introduced", []))
        used = refs(raw.get("used", []))
        prerequisites = []
        for item in raw.get("prerequisites", []):
            try:
                cid = self.resolve(str(item.get("concept", "")))
            except ValueError:
                continue
            prerequisites.append(
                Prerequisite(
                    concept=cid,
                    target=item.get("target"),
                    given=item.get("given"),
                    proposition=str(item.get("proposition", "")).strip(),
                    stated_in_text=bool(item.get("stated_in_text")),
                )
            )
        opened = [
            Question(id=f"{sentence_id}.q{n}", text=str(q.get("text", "")).strip())
            for n, q in enumerate(raw.get("questions_opened", []), start=1)
            if str(q.get("text", "")).strip()
        ]
        closed = list(
            dict.fromkeys(q for q in raw.get("questions_closed", []) if q in open_questions)
        )
        hits = {}
        for item in raw.get("misconceptions", []):
            # "addresses" wins when the model reports both for one item.
            if (
                item.get("id") in watch_list
                and item.get("relation") in ("contradicts", "addresses")
                and hits.get(item["id"]) != "addresses"
            ):
                hits[item["id"]] = item["relation"]
        role = raw.get("role")
        return Extraction(
            role=Role(role) if role in Role._value2member_map_ else None,
            experiment=raw.get("experiment"),
            introduced=introduced,
            used=used,
            prerequisites=prerequisites,
            questions_opened=opened,
            questions_closed=closed,
            misconceptions=[MisconceptionHit(id=k, relation=v) for k, v in hits.items()],
            claims=[str(c).strip() for c in raw.get("claims", []) if str(c).strip()],
        )
