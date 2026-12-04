"""Recognize local operations that directly advance an explicitly stated search task."""

import re

from brainlint.canonical import match_key
from brainlint.models import Role

_TOOL_GOAL = re.compile(
    r"^(?P<actor>[\w -]+?)\s+(?:helps?|lets?|allows?|enables?|помогает|позволяет)\s+", re.I
)
_READER_GOAL = re.compile(r"^(?:we (?:need|want) to|our goal is to|нам (?:нужно|надо))\s+", re.I)
_FIND = re.compile(
    r"\b(?:find|locate|spot|detect|identify|найти|обнаружить|выявить|определить)\s+",
    re.I,
)
_OBSERVE = r"(?:measures?|counts?|scans?|detects?|измеряет|считает|сканирует|обнаруживает)"
_NEGATION = re.compile(r"\b(?:not|never|cannot|не|нельзя)\b", re.I)


def _words(text):
    return set(match_key(text).split())


def _same_actor(subject, previous, sentence, extraction):
    ids = {
        ref.concept
        for ref in [*previous.used, *previous.introduced]
        if ref.span and match_key(ref.surface) == match_key(subject)
    }
    return any(
        ref.span and ref.concept in ids and sentence.text.startswith(ref.surface + " ")
        for ref in [*extraction.used, *extraction.introduced]
    )


def _comparison(goal, operation):
    """Both the thing being checked and the sought property must survive the comparison."""
    parts = re.search(
        r"\b(?:pairs?|compares?|matches?|checks?|сравнивает|сопоставляет|сверяет)\s+"
        r"(.+?)\s+(?:with|against|to|с|со)\s+(.+)",
        operation,
    )
    if not parts:
        return False
    observed, standard = parts.groups()
    # A discrepancy task names both an owner and the attribute whose value is suspect.
    mismatch = re.fullmatch(
        r"(?:which|the|a|an)?\s*(\w+)\s+.+?\b(?:wrong|incorrect)\s+(\w+)", goal
    ) or re.fullmatch(r"(\w+),?\s+.+?\b(?:неверн\w*|ошибочн\w*)\s+(\w+)", goal)
    if mismatch:
        owner, attribute = (match_key(term) for term in mismatch.groups())
        # In a movement goal the named endpoint is also the destination.
        # Merely comparing a property of the right item to the right reference
        # (such as a colour to an assigned destination) is insufficient.
        measured = _words(observed)
        checks_attribute = attribute in measured or (
            "destination" in measured
            and re.search(r"\b(?:went|sent|shipped|delivered|routed) to\b", goal)
        )
        return bool(owner in measured and checks_attribute and attribute in _words(standard))

    # A missing unit can be found by comparing its identifiers with the expected sequence.
    missing = re.match(r"(?:(?:a|an|the) )?(?:missing|пропущенн\w*)\s+(\w+)\b", goal)
    if missing and re.search(r"\b(?:consecutive|sequential|последовательност\w*)\b", standard):
        return missing.group(1)
    return False


def _first_event_location(goal, operation):
    """Match a requested first occurrence to a reported component exhibiting that event."""
    location = re.fullmatch(r"(?:(?:the (?:point|place) )?where|(?:место,? )?где) (.+)", goal)
    if not location:
        return False
    occurrence = re.fullmatch(r"(.+?)\s+(?:first|впервые)\s+(.+)", location[1])
    if not occurrence:
        return False
    result = re.search(
        r"\b(?:prints?|reports?|marks?|lists?|shows?|печатает|отмечает|показывает|выводит)\b"
        r"[^.!?;]*?\b(?:first|перв(?:ого|ый|ую|ой)) (\w+) (\w+)",
        operation,
    )
    if not result:
        return False
    event, component = result.groups()
    # Compare the event and its bearer independently. A paraphrase of the event
    # never licenses changing the component that experienced it.
    event_root = re.sub(r"(?:ing|ed|ющ(?:его|ий|ую|ей)|вш(?:его|ий|ую|ей))$", "", event)
    same_event = len(event_root) >= 4 and re.search(
        rf"\b{re.escape(event_root)}(?:s|es|ed|ing|ет|ют|ит|ят)?\b", occurrence[2]
    )
    bearer, predicate = occurrence.groups()
    # Leak is also expressed as a boundary letting fluid through. The visible
    # leak site can be the joint or seam at which the seal fails.
    if re.fullmatch(r"leak(?:ing|y)|(?:про)?текающ\w*", event):
        same_event = same_event or re.search(
            r"\b(?:lets? (?:water|fluid|liquid|air) (?:through|out)|"
            r"пропускает (?:воду|жидкость|воздух))\b",
            predicate,
        )
        if re.fullmatch(r"joint|seam|стык\w*|шов|шва", component):
            bearer = re.sub(r"\b(?:seal|уплотнени\w*)\b", component, bearer, count=1)
    # Keep the whole noun phrase, including an assembly, qualifier or location.
    # Matching the component type alone would silently swap two named circuits.
    requested = match_key(bearer)
    reported = match_key(operation[result.start(2) :])
    return bool(same_event and requested and (reported + " ").startswith(requested + " "))


def serves_purpose(previous, sentence, extraction):
    if previous is None or extraction.role != Role.MECHANISM:
        return False
    prior, facts = previous
    purpose = _TOOL_GOAL.match(prior.text) or _READER_GOAL.match(prior.text)
    if not purpose or _NEGATION.search(sentence.text) or _NEGATION.search(prior.text):
        return False
    if "actor" in purpose.groupdict() and not _same_actor(
        purpose["actor"], facts, sentence, extraction
    ):
        return False
    target = _FIND.search(prior.text, purpose.end())
    if not target:
        return False
    goal = prior.text[target.end() :].casefold().rstrip(".!?")
    operation = sentence.text.casefold()
    if _first_event_location(goal, operation):
        return True
    comparison = _comparison(goal, operation)
    if comparison is True:
        return True

    refs = [*facts.used, *facts.introduced]
    for ref in extraction.used:
        if not ref.span:
            continue
        sources = [p.surface.casefold() for p in refs if p.span and p.concept == ref.concept]
        if not sources:
            continue
        surface = re.escape(ref.surface.casefold())
        # Require an annotation of the sought unit itself in the goal. A location
        # ("on a page") cannot stand in for the missing item ("a signature").
        if (
            comparison
            and any(match_key(comparison) in _words(label) for label in sources)
            and re.search(r"\b(?:numbers?|identifiers?|номера|номеров)\b", ref.surface.casefold())
        ):
            return True
        if any(match_key(goal) == match_key(label) for label in sources) and re.search(
            rf"\b{_OBSERVE}\s+{surface}(?!\w)", operation
        ):
            return True
        if (
            any(goal.endswith(label) for label in sources)
            and re.fullmatch(
                r"(?:(?:a|an|the) )?(?:overweight|underweight|"
                r"слишком (?:тяж[ёе]л|л[её]г)\w*)\s+\w+",
                goal,
            )
            and re.search(
                rf"\b(?:weighs?|взвешивает)\s+(?:(?:each|the|кажд\w*)\s+)?{surface}(?!\w)",
                operation,
            )
        ):
            return True
        # A local comprehension goal is motivated by a running inventory of what
        # the document established, taken at the requested unit of granularity.
        unit = re.match(r"(?:the |a )?(\w+)\s+where\b", goal)
        if (
            unit
            and any(label in goal for label in sources)
            and re.search(
                r"\b(?:lose (?:the thread|track)|become confused|need an explanation)\b", goal
            )
            and re.search(rf"\b{re.escape(unit[1])}\s+at a time\b", operation)
            and re.search(
                r"\b(?:tracks?|records?|notes?)\b.+\b(?:explained|established|introduced)\b",
                operation,
            )
        ):
            return True
    return False
