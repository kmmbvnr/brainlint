"""Per-sentence decisions in D15 priority order, based on the reader before the step."""

from __future__ import annotations

import re
from collections import defaultdict

from brainlint.canonical import match_key
from brainlint.models import Decision, Extraction, Persona, ReaderState, Role, Sentence, Signal
from brainlint.terms import TermEvidence

PRIORITY = ("MIS001", "REF001", "LOD003", "LOD002", "QUD001", "MEM001", "LOD001", "RED001")


_CALENDAR_PERIOD = re.compile(
    r"^this\s+(?:morning|afternoon|evening|week|month|quarter|year)\b", re.I
)


_PURPOSE = re.compile(
    r"^([\w -]+?)\s+(?:helps?|lets?|allows?|enables?|помогает|позволяет)\s+(.+)", re.I
)


# Only infer links for operations whose observable result answers the stated task.
# Unknown purpose/operation pairs leave the normal QUD001 decision in place.
_FIND = r"(?:find|spot|detect|identify|найти|обнаружить|выявить)"
_OPERATIONS = (
    (
        rf"{_FIND} (?:an? )?(?:overweight|underweight|слишком тяж[её]л\w*|перегруженн\w*)",
        r"(?:weighs?|взвешивает)\s+(?:(?:each|every|the|a|каждую|каждый|каждое)\s+)?{target}(?!\w)",
    ),
    (
        rf"{_FIND} (?:an? )?(?:missing|пропущенн\w*)",
        r"(?:compares?\b.+\bwith\b.+\bconsecutive|сравнивает\b.+\bс последовательностью)",
    ),
    (
        rf"{_FIND} (?:the |a )?(?:sentence|passage|предложение|отрывок)\b"
        r"[^.!?;]*\b(?:lose the thread|lose track|потерять нить)",
        r"(?:reads?\b[^.!?;]*sentence at a time\b[^.!?;]*\btracks?\b[^.!?;]*\bexplained|"
        r"читает\b[^.!?;]*по одному предложению\b[^.!?;]*\bотслеживает\b[^.!?;]*объясн)",
    ),
)


def _serves_task(task, action, target_surface):
    # A direct observation of the sought object (e.g. spot cracks / measure cracks).
    target = re.escape(target_surface)
    goal = re.search(rf"\b{_FIND}\s+{target}[.!?]?$", task, re.I)
    if goal and re.match(rf"(?:measures?|измеряет)\s+{target}(?!\w)", action, re.I):
        return True
    return any(
        re.search(r"\b" + goal + r"\b", task, re.I)
        and re.match(operation.format(target=target), action, re.I)
        for goal, operation in _OPERATIONS
    )


def _purpose_link(previous, sentence, extraction):
    """For an explicit purpose, require the same acting subject and a shared task reference."""
    if previous is None or extraction.role != Role.MECHANISM:
        return None
    prior, facts = previous
    if facts.role not in (Role.CLAIM, Role.MOTIVATION):
        return None
    purpose = _PURPOSE.match(prior.text)
    if not purpose:
        return None
    subject, task = purpose.groups()
    refs = [*facts.introduced, *facts.used]
    actors = {r.concept for r in refs if r.span and match_key(r.surface) == match_key(subject)}
    targets = {
        r.concept
        for r in refs
        if r.span
        and r.concept not in actors
        and re.search(r"(?<!\w)" + re.escape(r.surface) + r"(?!\w)", task, re.I)
    }
    for actor in extraction.used:
        if actor.concept not in actors or not actor.span:
            continue
        prefix = re.match(re.escape(actor.surface) + r"\s+", sentence.text, re.I)
        if prefix:
            action = sentence.text[prefix.end() :]
            return any(
                r.span and r.concept in targets and _serves_task(task, action, r.surface)
                for r in extraction.used
            )
    return False


def _points_back(text, surface):
    if not surface:
        return False
    # A demonstrative, or a relative clause explicitly claiming an earlier mention.
    if not _CALENDAR_PERIOD.match(surface) and re.match(
        r"^(?:this|that|these|those|it|they|them|the same|эт(?:от|а|о|у|и|ой|им|их|ого)|тот же)\b",
        surface,
        re.I,
    ):
        return True
    return bool(
        re.search(
            re.escape(surface) + r"\s*,?\s*(?:(?:that |which )?(?:we |I )?"
            r"(?:mentioned|discussed|described) (?:above|earlier)"
            r"|(?:о )?котор\w* [^.!?]{0,40}(?:ранее|выше|раньше))",
            text,
            re.I,
        )
    )


class RuleDecider:
    def __init__(self, config, goal=None):
        self.goal = goal
        self.threshold = config.rule("RED002").params["threshold"]
        self.off_goal = config.rule("RED002").enabled
        self.semantic = {
            rid: config.rule(rid).params["threshold"]
            for rid in ("LOD003", "RED001", "MIS001")
            if config.rule(rid).enabled and config.rule(rid).params["method"] == "decisions"
        }
        self.scores = {}
        self.purpose_link = None
        self.vocabulary = config.require_personas().concepts
        self.terms = TermEvidence(config.require_personas().vocabulary())
        self.enabled = {rule for rule in PRIORITY if config.rule(rule).enabled}

    def prepare_predicates(self, sentence, extraction, personas, states, previous=None):
        self.purpose_link = _purpose_link(previous, sentence, extraction)
        self.scores = {}
        if not self.semantic or self.goal is None:
            return
        from brainlint.goals import PROMPTS, layout_body

        readers = [(p, states[p.id]) for p in personas]
        shared = []
        clash = {h.id for h in extraction.misconceptions if h.relation == "contradicts"}
        clash -= {h.id for h in extraction.misconceptions if h.relation == "addresses"}
        for p, state in readers:
            if "LOD003" in self.semantic:
                shared.append(f"{p.id}_LOD003")
            if "MIS001" in self.semantic and state.beliefs.intersection(clash):
                shared.append(f"{p.id}_MIS001")
        if shared:
            body = layout_body(sentence, extraction, readers, PROMPTS)
            self.scores.update(
                self.goal.answers(body, shared, f"shared decision for {sentence.id}")
            )
        if "RED001" in self.semantic:
            for p, state in readers:
                names = [f"{p.id}_RED001"]
                if self.off_goal and p.goal.strip():
                    names.append(f"{p.id}_RED002")
                body = layout_body(sentence, extraction, [(p, state)], PROMPTS)
                self.scores.update(
                    self.goal.answers(body, names, f"decision for {sentence.id}, {p.id}")
                )

    def mentions(self, heading, refs):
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
        goal_probability = self.scores.get(f"{persona.id}_RED002")
        if (
            self.off_goal
            and self.goal is not None
            and persona.goal.strip()
            and "RED001" not in self.semantic
        ):
            goal_probability = self.goal.evaluate(sentence, extraction, persona, state)
        refs = [*extraction.introduced, *extraction.used]

        def quote(ref):
            return ref.surface if ref.surface and ref.surface in sentence.text else sentence.text

        anchor = next((quote(r) for r in refs if r.span), sentence.text)
        evidence = {}
        objects = {}
        detail = {}
        related = {}
        concepts = defaultdict(list)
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
                and not (prior and prior.last_seen)
                and _points_back(sentence.text, ref.surface)
            ):
                evidence.setdefault("REF001", quote(ref))
                concepts["REF001"].append(ref.concept)
            if (
                ref.concept not in introduced
                and state.level(ref.concept) < 2
                and not (prior and prior.taught)
                and (term := self.terms.quote(ref, sentence.text))
            ):
                if "LOD003" not in evidence:
                    objects["LOD003"] = ref.concept
                evidence.setdefault("LOD003", term)
                concepts["LOD003"].append(ref.concept)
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
                if pre.proposition.strip():
                    objects["LOD002"] = pre.concept
                detail["LOD002"] = pre.proposition.rstrip(".") or anchor
                break

        linked = any(
            q.id in extraction.questions_closed
            or (q.id == f"heading-{sentence.section}" and self.mentions(q.text, refs))
            for q in state.open_questions
        )
        unmotivated = (
            extraction.role == Role.MECHANISM
            and any(state.level(c) < 2 for c in introduced)
            and not linked
            and not (
                self.purpose_link
                if self.purpose_link is not None
                else state.previous_role == Role.MOTIVATION
            )
        )
        if unmotivated and not state.unmotivated_run:
            evidence["QUD001"] = anchor
            concepts["QUD001"] = sorted(c for c in introduced if state.level(c) < 2)
        state.unmotivated_run = unmotivated

        loaded = self.terms.loaded_refs(sentence, extraction, state)
        if len(loaded) > persona.load_ceiling:
            dense = [quote(r) for r in loaded]
            concepts["LOD001"] = [r.concept for r in loaded]
            evidence["LOD001"] = dense[0]
            detail["LOD001"] = ", ".join(dict.fromkeys(dense))
        if (
            extraction.role in (Role.FILLER, Role.PARAPHRASE)
            and not introduced
            and not set(extraction.claims) - state.claims
        ):
            evidence["RED001"] = sentence.text
        for rule, threshold in self.semantic.items():
            p = self.scores.get(f"{persona.id}_{rule}")
            if p is None or p < threshold:
                evidence.pop(rule, None)
        ranked = [rule for rule in PRIORITY if rule in evidence and rule in self.enabled]
        if goal_probability is not None and goal_probability >= self.threshold:
            evidence["RED002"] = sentence.text
            detail["RED002"] = persona.goal.strip().rstrip(".")
            position = ranked.index("RED001") if "RED001" in ranked else len(ranked)
            ranked.insert(position, "RED002")
        if not ranked:
            return Decision()
        signals = [
            Signal(
                rule_id=rule,
                quote=evidence[rule],
                detail=detail.get(rule, ""),
                related=related.get(rule, []),
                concepts=concepts[rule],
                object_id=objects.get(rule, ""),
            )
            for rule in ranked
        ]
        return Decision(signals=signals[:1], candidates=signals, also=ranked[1:])
