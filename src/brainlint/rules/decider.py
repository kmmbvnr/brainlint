"""Per-sentence decisions in D15 priority order, based on the reader before the step."""

from __future__ import annotations

from brainlint.models import Decision, Extraction, Persona, ReaderState, Role, Sentence, Signal

PRIORITY = ("MIS001", "LOD003", "LOD002", "QUD001", "MEM001", "LOD001", "RED001")


class RuleDecider:
    def __init__(self, config):
        self.enabled = {rule for rule in PRIORITY if config.rule(rule).enabled}

    def decide(
        self, sentence: Sentence, extraction: Extraction, persona: Persona, state: ReaderState
    ) -> Decision:
        evidence = {}
        introduced = {r.concept for r in extraction.introduced}
        addressed = {hit.id for hit in extraction.misconceptions if hit.relation == "addresses"}
        for hit in extraction.misconceptions:
            if hit.id in state.beliefs - addressed and hit.relation == "contradicts":
                evidence["MIS001"] = sentence.text
                break
        for ref in extraction.used:
            prior = state.concepts.get(ref.concept)
            if (
                ref.concept not in introduced
                and state.level(ref.concept) < 2
                and not (prior and prior.taught)
            ):
                evidence.setdefault("LOD003", ref.surface or sentence.text)
            if prior and prior.cold and not ref.named and extraction.role != Role.RECAP:
                evidence.setdefault("MEM001", ref.surface or sentence.text)
        for pre in extraction.prerequisites:
            if (
                not pre.stated_in_text
                and pre.concept not in introduced
                and state.level(pre.concept) < 2
            ):
                evidence["LOD002"] = sentence.text
                break

        linked = any(
            q.id in extraction.questions_closed or q.id == f"heading-{sentence.section}"
            for q in state.open_questions
        )
        unmotivated = (
            extraction.role == Role.MECHANISM
            and any(state.level(c) < 2 for c in introduced)
            and not linked
            and state.previous_role != Role.MOTIVATION
        )
        if unmotivated and not state.unmotivated_run:
            evidence["QUD001"] = sentence.text
        state.unmotivated_run = unmotivated

        if state.load(extraction) > persona.load_ceiling:
            evidence["LOD001"] = sentence.text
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
            signals=[Signal(rule_id=winner, note=f"“{evidence[winner]}”")], also=ranked[1:]
        )
