"""Conservative equivalences for paraphrased premises in existing extraction records."""

import re

from brainlint.models import Extraction, Role


def _words(text: str) -> str:
    return " ".join(text.casefold().replace("’", "'").strip(" .").split())


def _participant(name: str) -> str:
    return name.removeprefix("the ").strip("«»")


def _precedence(text: str) -> tuple[str, ...] | None:
    # Bind the setting as well as the two ordered participants. Switching an
    # admission or dispatch policy to a different setting changes its meaning.
    scope = re.fullmatch(r"(at [\w-]+|при [\w-]+),? (.+)", text)
    if not scope:
        return None
    setting, clause = scope.groups()
    noun = r"([\w-]+(?: [\w-]+){0,4}?)"
    for pattern, inverse in (
        (rf"{noun} (?:has priority|takes precedence) over {noun}", False),
        (rf"{noun} (?:must )?yields?(?: its place)? to {noun}", True),
    ):
        match = re.fullmatch(pattern, clause)
        if match:
            first, second = map(_participant, match.groups())
            return (
                ("precedence", setting, second, first)
                if inverse
                else ("precedence", setting, first, second)
            )
    # The nominative label of the lower-priority participant can take the
    # instrumental ending after перед. Handle that case in the comparison,
    # without stemming distinct proper names throughout the passage.
    match = re.fullmatch(r"«([^»]+)» имеет приоритет перед «([^»]+)»", clause)
    if match:
        return ("precedence-instrumental", setting, *match.groups())
    match = re.fullmatch(
        r"приоритет у (?:записи )?«([^»]+)», следующей ид[её]т (?:запись )?«([^»]+)»", clause
    )
    if match:
        return ("precedence", setting, *match.groups())
    return None


def _cycle(text: str) -> tuple[str, ...] | None:
    # One spin per circuit and equal spin/circuit periods describe the same
    # frequency. Both the moving body and the centre must stay bound.
    body = r"([\w-]+(?: [\w-]+){0,3})"
    for pattern in (
        rf"{body} (?:rotates|spins) once (?:for each|per) (?:revolution|orbit) "
        rf"(?:around|about) {body}",
        rf"{body}'s (?:rotation|spin) period equals its (?:revolution|orbital) period "
        rf"(?:around|about) {body}",
        rf"{body} (?:rotates|spins) on its axis in (?:exactly )?the same time "
        rf"(?:that )?it takes to (?:revolve|orbit) (?:around|about) {body}",
    ):
        match = re.fullmatch(pattern, text)
        if match:
            return ("equal-periods", *map(_participant, match.groups()))
    return None


def _relation(text: str) -> tuple[str, ...] | None:
    return _precedence(text) or _cycle(text)


def _same(required: tuple[str, ...], observed: tuple[str, ...] | None) -> bool:
    if not observed:
        return False
    if required[0] == "precedence-instrumental" and observed[0] == "precedence":
        label = observed[-1]
        return required[1:3] == observed[1:3] and required[-1] in (
            label,
            label + "ом",
            label + "ем",
        )
    return required == observed


def _premise(premise: str, conclusion: str) -> tuple[str, ...] | None:
    clause, delimiter, effect = premise.partition(", keeping ")
    if delimiter:
        # Some observations append the already-read consequence. Only discount
        # it if the same actor and effect are actually in that earlier claim.
        actor = re.match(r"(.+?) (?:rotates|spins) ", clause)
        if not actor:
            return None
        restated = f"{actor[1]} keeps {effect}"
        for old, new in ((" side ", " face "), (" oriented ", " turned ")):
            restated = restated.replace(old, new)
            conclusion = conclusion.replace(old, new)
        if conclusion.replace(" always keeps ", " keeps ") != restated:
            return None
    return _relation(clause)


def grounded_repair(gap: dict, source: str, extraction: Extraction) -> bool:
    """Match a positive assertion to an earlier missing relation, never a future clause."""
    if extraction.role not in (Role.MECHANISM, Role.DEFINITION, Role.CLAIM, Role.EXAMPLE):
        return False
    premise = _words(gap["premise"])
    conclusions = [_words(claim) for claim in gap["given"]]
    # A current atomic assertion may be followed by a separate consequence.
    # That consequence keeps all its own prerequisites.
    assertion = re.split(r", (?:so |поэтому )", _words(source), maxsplit=1)[0]
    if not any(
        ref.concept == gap["concept"] and (ref.span or _words(ref.surface) == assertion)
        for ref in extraction.introduced
    ):
        return False
    observed = _relation(assertion)
    if not observed:
        return False
    if not any(_same(observed, _relation(_words(claim))) for claim in extraction.claims):
        return False
    return any(
        required and _same(required, observed)
        for required in (_premise(premise, conclusion) for conclusion in conclusions or [""])
    )
