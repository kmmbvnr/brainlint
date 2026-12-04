"""Per-sentence decisions in D15 priority order, based on the reader before the step."""

from __future__ import annotations

from brainlint.canonical import match_key
from brainlint.models import Decision, Extraction, Persona, ReaderState, Role, Sentence, Signal

PRIORITY = ("MIS001", "LOD003", "LOD002", "QUD001", "MEM001", "LOD001", "RED001")


class RuleDecider:
    def __init__(self, config):
        self.vocabulary = config.require_personas().concepts
        self.enabled = {rule for rule in PRIORITY if config.rule(rule).enabled}

    def _heading_mentions(self, heading, refs):
        words = f" {match_key(heading)} "
        for ref in refs:
            names = [ref.concept.removeprefix("new:")]
            if ref.named:
                names.append(ref.surface)
            concept = self.vocabulary.get(ref.concept)
            if concept:
                names.extend([concept.label, *concept.aliases])
            for name in names:
                key = match_key(name)
                if key and f" {key} " in words:
                    return True
        return False

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        refs = [*extraction.introduced, *extraction.used]

        def quote(ref):
            return ref.surface if ref.surface and ref.surface in sentence.text else sentence.text

        anchor = next((quote(r) for r in refs if r.span), sentence.text)
        evidence = {}
        detail = {}
        related = {}
        introduced = {r.concept for r in extraction.introduced}
        addressed = {hit.id for hit in extraction.misconceptions if hit.relation == "addresses"}
        for hit in extraction.misconceptions:
            if hit.id in state.beliefs - addressed and hit.relation == "contradicts":
                evidence["MIS001"] = anchor
                detail["MIS001"] = next(
                    b.text.rstrip(".") for b in persona.misconceptions if b.id == hit.id
                )
                break
        for ref in extraction.used:
            prior = state.concepts.get(ref.concept)
            if (
                ref.concept not in introduced
                and state.level(ref.concept) < 2
                and not (prior and prior.taught)
            ):
                evidence.setdefault("LOD003", quote(ref))
            if (
                prior
                and prior.cold
                and ref.concept not in introduced
                and extraction.role != Role.RECAP
                and "MEM001" not in evidence
            ):
                evidence["MEM001"] = quote(ref)
                label = self.vocabulary.get(ref.concept)
                detail["MEM001"] = label.label if label and label.label else prior.surface
                related["MEM001"] = [prior.last_seen]
        for pre in extraction.prerequisites:
            if (
                not pre.stated_in_text
                and pre.concept not in introduced
                and state.level(pre.concept) < 2
            ):
                evidence["LOD002"] = anchor
                detail["LOD002"] = pre.proposition.rstrip(".") or anchor
                break

        linked = any(
            q.id in extraction.questions_closed
            or (q.id == f"heading-{sentence.section}" and self._heading_mentions(q.text, refs))
            for q in state.open_questions
        )
        unmotivated = (
            extraction.role == Role.MECHANISM
            and any(state.level(c) < 2 for c in introduced)
            and not linked
            and state.previous_role != Role.MOTIVATION
        )
        if unmotivated and not state.unmotivated_run:
            evidence["QUD001"] = anchor
        state.unmotivated_run = unmotivated

        if state.load(extraction) > persona.load_ceiling:
            dense = [
                quote(r)
                for r in refs
                if state.level(r.concept) < 2 or state.concepts[r.concept].cold
            ]
            evidence["LOD001"] = dense[0]
            detail["LOD001"] = ", ".join(dict.fromkeys(dense))
        if (
            extraction.role in (Role.FILLER, Role.PARAPHRASE)
            and not introduced
            and not set(extraction.claims) - state.claims
        ):
            evidence["RED001"] = sentence.text
        ranked = [rule for rule in PRIORITY if rule in evidence and rule in self.enabled]
        if not ranked:
            return Decision()
        winner = ranked[0]
        return Decision(
            signals=[
                Signal(
                    rule_id=winner,
                    quote=evidence[winner],
                    detail=detail.get(winner, ""),
                    related=related.get(winner, []),
                )
            ],
            also=ranked[1:],
        )
