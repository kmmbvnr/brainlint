"""Word-clock activation and the knowledge a reader gains from one sentence."""

from __future__ import annotations

import math
import re

from brainlint.config import MemoryParameters
from brainlint.models import (
    ConceptState,
    Extraction,
    Mastery,
    Persona,
    ReaderState,
    Reference,
    Role,
    Sentence,
)


def word_count(text: str) -> int:
    return len(re.findall(r"\w+(?:[-’']\w+)*", text))


def prepare(
    state: ReaderState, extraction: Extraction, now: float, number: int, memory: MemoryParameters
) -> None:
    """Compute activation only for concepts this step needs, before refreshing their traces."""
    for cid in extraction.concept_ids():
        concept = state.concepts.get(cid)
        if not concept or not concept.mentions:
            continue
        last_timed_step = concept.last_step if concept.taught else concept.last_named_step
        if number - last_timed_step <= memory.hot_window_clauses:
            concept.activation = 1.0
            concept.cold = False
            continue
        concept.activation = math.log(
            sum(max(now - seen, 1.0) ** -memory.decay_d for seen in concept.mentions)
        )
        concept.cold = concept.activation < memory.activation_threshold


def advance(
    state: ReaderState,
    persona: Persona,
    sentence: Sentence,
    extraction: Extraction,
    end_time: float,
    number: int,
) -> list[Reference]:
    """Return the named uses that refreshed recognition without teaching the term."""
    named_uses = {r.concept: r for r in reversed(extraction.used) if r.named and r.span}
    exposures = []
    defined = {r.concept for r in extraction.introduced}
    for cid in extraction.concept_ids():
        concept = state.concepts.setdefault(cid, ConceptState(level=Mastery.UNKNOWN))
        was_taught = concept.taught
        if extraction.role == Role.EXAMPLE:
            if concept.level < Mastery.OPERATIONAL:
                concept.operational_at = sentence
                concept.level = Mastery.OPERATIONAL
            concept.taught = True
        elif cid in defined:
            concept.level = max(concept.level, Mastery.HEARD_OF)
            concept.taught = True
        if concept.taught and persona.overlay.get(cid, Mastery.UNKNOWN) < Mastery.OPERATIONAL:
            if not was_taught:
                # Seeing the name earlier did not rehearse this explanation.
                concept.mentions.clear()
            concept.mentions.append(end_time)
        elif concept.level == Mastery.HEARD_OF and cid in named_uses:
            concept.mentions.append(end_time)
            concept.last_named_step = number
            exposures.append(named_uses[cid])
        concept.last_seen = sentence.id
        concept.last_step = number
        concept.cold = False
    for ref in (*extraction.introduced, *extraction.used):
        if ref.surface and (ref.named or not state.concepts[ref.concept].surface):
            state.concepts[ref.concept].surface = ref.surface
    state.beliefs.difference_update(
        hit.id for hit in extraction.misconceptions if hit.relation == "addresses"
    )
    state.claims.update(extraction.claims)
    state.previous_role = extraction.role
    return exposures
