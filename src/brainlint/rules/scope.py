"""Recognize an explicit extension of a locally bounded relationship."""

import re

from brainlint.canonical import match_key
from brainlint.models import Role, Signal

# Capture the qualifier itself so the author can inspect the original boundary.
_BOUND = re.compile(
    r"\b(?:(?:at|for|under|within|in) (?:very |relatively )?(?:low|high|small|large|moderate) "
    r"(?P<en>[\w-]+)|(?:при|для) (?:очень |сравнительно )?"
    r"(?:мал\w*|низк\w*|высок\w*|больш\w*|умеренн\w*) (?P<ru>[\w-]+)|"
    r"(?P<range>between|from|от) (?P<lo>\d+(?:[.,]\d+)?)\s+(?:and|to|до) "
    r"(?P<hi>\d+(?:[.,]\d+)?)\s*(?P<unit>[a-zа-яё%°][\w%°/-]*)|"
    r"(?P<direction>below|above|up to|ниже|выше|до) "
    r"(?P<edge>\d+(?:[.,]\d+)?)\s*(?P<limit>[a-zа-яё%°][\w%°/-]*))",
    re.I,
)
_EXTENDED = re.compile(
    r"\b(?:(?:any|all|every) (?P<en>[\w-]+)|(?:люб\w*|всех|всяк\w*) (?P<ru>[\w-]+)|"
    r"(?P<outside>(?:outside|beyond) (?:this|that|the tested|the stated) (?:range|regime)|"
    r"(?:вне|за пределами) (?:этого|указанного|проверенного) (?:диапазона|режима)))",
    re.I,
)
_APPLICATION = re.compile(
    r"\b(?:predict\w*|extrapolat\w*|calculat\w*|apply|applies|valid|holds|same "
    r"(?:rule|formula|relationship)|предсказ\w*|предскаж\w*|прогноз\w*|рассчит\w*|"
    r"вычисл\w*|примен\w*|верн\w*|действует|та же зависимость)\b",
    re.I,
)
_RELATION = re.compile(
    r"\b(?:rule|formula|ratio|curve|model|calibration|conversion|coefficient|proportion\w*|"
    r"зависимост\w*|формул\w*|правил\w*|коэффициент\w*|калибров\w*|пропорциональ\w*)\b",
    re.I,
)
_QUALIFIED = re.compile(
    r"\b(?:not|never|cannot|whether|if|unless|might|unverified|untested|within|provided|"
    r"in this (?:range|regime)|only|independently|"
    r"не|нельзя|если|ли|лишь|только|в пределах|при условии|"
    r"в этом (?:диапазоне|режиме)|независимо провер\w*)\b",
    re.I,
)


def _outside_quantity(bound, text):
    unit = bound.group("unit") or bound.group("limit")
    if not unit:
        return None
    quantities = list(
        re.finditer(r"(?<![\w.,+−-])(\d+(?:[.,]\d+)?)\s*" + re.escape(unit) + r"(?!\w)", text, re.I)
    )
    if len(quantities) != 1:
        return None
    quantity = quantities[0]
    value = float(quantity[1].replace(",", "."))
    if bound.group("range"):
        low, high = (float(bound[k].replace(",", ".")) for k in ("lo", "hi"))
        outside = low <= high and not low <= value <= high
    else:
        edge = float(bound["edge"].replace(",", "."))
        outside = value < edge if bound["direction"].lower() in ("above", "выше") else value > edge
    return quantity[0] if outside else None


def scope_extension(sentence, extraction, history):
    text = sentence.text
    if (
        extraction.role not in (Role.CLAIM, Role.MECHANISM)
        or "?" in text
        or _BOUND.search(text)
        or _QUALIFIED.search(text)
        or not _APPLICATION.search(text)
    ):
        return None
    wider = _EXTENDED.search(text)
    if not wider and not re.search(r"\d", text):
        return None
    current = set(extraction.concept_ids())
    for earlier, e in reversed(history):
        bound = _BOUND.search(earlier.text)
        if not bound or e.role not in (Role.CLAIM, Role.DEFINITION, Role.MECHANISM):
            continue
        axis = bound.group("en") or bound.group("ru")
        if wider:
            if not wider.group("outside"):
                name = wider.group("en") or wider.group("ru")
                if match_key(name) not in match_key(earlier.text).split():
                    continue
                if axis and match_key(axis) != match_key(name):
                    continue
            claim = wider[0]
        else:
            claim = _outside_quantity(bound, text)
            if not claim:
                continue
        # Sharing the quantity being varied is insufficient. Require evidence
        # that the conclusion uses the relationship from this earlier sentence.
        relation = {
            r.concept
            for r in e.introduced
            if r.span and match_key(r.surface) != match_key(axis or "")
        }
        relation.update(r.concept for r in e.used if r.span and _RELATION.search(r.surface))
        shared = current.intersection(e.concept_ids())
        cited = any(
            p.target
            and p.target.casefold() in text.casefold()
            and p.given
            and bound[0].casefold() in p.given.casefold()
            for p in extraction.prerequisites
        )
        if not (shared & relation or (len(shared) >= 2 and cited)):
            continue
        return Signal(
            rule_id="LOD002",
            variant="scope_extension",
            quote=claim,
            detail=bound[0],
            related=[earlier.id],
        )
    return None
