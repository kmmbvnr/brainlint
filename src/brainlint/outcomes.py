"""Describe changes from each reader's starting overlay using the completed reading trace."""

import re
from collections import Counter
from itertools import groupby

from brainlint.models import Mastery, Role


def _procedure(steps, locations):
    """Select a coherent instruction sequence from one section, in source order."""
    best = []
    purpose = []
    for (section, role), grouped in groupby(
        enumerate(steps), key=lambda pair: (pair[1].sentence.section, pair[1].extraction.role)
    ):
        if role != Role.INSTRUCTION:
            continue
        block = list(grouped)
        # A lead-in ending in a colon introduces the steps but is not itself a step.
        actions = [step for _, step in block if not step.sentence.text.rstrip().endswith(":")]
        if len(actions) <= len(best):
            continue
        block_concepts = {cid for step in actions for cid in step.extraction.concept_ids()}
        following = block[-1][0] + 1
        reason = []
        if following < len(steps) and steps[following].sentence.section == section:
            next_step = steps[following]
            e = next_step.extraction
            if e.role == Role.MOTIVATION or (
                e.role in (Role.CLAIM, Role.MECHANISM)
                and block_concepts.intersection(e.concept_ids())
                and re.search(
                    r"\b(?:so that|in order to|want|helps?|prevents?|ensures?|"
                    r"чтобы|помогает|позволяет|предотвращает)\b",
                    next_step.sentence.text,
                    re.I,
                )
            ):
                reason = [
                    {
                        "text": e.claims[0] if e.claims else next_step.sentence.text,
                        "source": next_step.sentence.text,
                        **locations[next_step.sentence.id],
                    }
                ]
        if len(actions) >= 2 or reason:
            best, purpose = actions, reason

    instructions = []
    concepts = set()
    for step in best:
        sentence = step.sentence
        loc = locations[sentence.id]
        concepts.update(step.extraction.concept_ids())
        # Splitters may leave a Markdown emphasis delimiter on a list item's first sentence.
        text = (
            sentence.text.removeprefix("*")
            if re.match(r"^\*[A-ZА-ЯЁ]", sentence.text)
            else sentence.text
        )
        if (
            instructions
            and instructions[-1]["line"] == loc["line"]
            and (len(instructions[-1]["text"]) + len(text) < 160)
        ):
            item = instructions[-1]
            item["text"] += " " + text
            item["sentences"].append(sentence.id)
            item["source"] += " " + sentence.text
        else:
            instructions.append(
                {"text": text, "source": sentence.text, "sentences": [sentence.id], **loc}
            )
    return instructions, purpose, concepts


def reader_outcomes(personas, states, steps, sections, index):
    locations = {}
    sources = {}
    labels = {}
    first_seen = {}
    mentions = Counter()
    explained = set()
    explanations = {}
    introduced = {}
    demonstrated = {}
    addressed = {}
    refreshed = {p.id: {} for p in personas.personas}
    explanatory = []
    for step in steps:
        sentence, extraction = step.sentence, step.extraction
        loc = {"sentence": sentence.id, "line": index.position(sentence.span[0])[0]}
        locations[sentence.id] = loc
        sources[sentence.id] = sentence.text
        mentions.update(extraction.concept_ids())
        for ref in (*extraction.introduced, *extraction.used):
            first_seen.setdefault(ref.concept, loc)
            if ref.named and ref.span and ref.surface:
                labels.setdefault(ref.concept, ref.surface)
            if extraction.role == Role.EXAMPLE:
                demonstrated.setdefault(ref.concept, loc)
        for ref in extraction.introduced:
            if ref.concept not in introduced and ref.named and ref.span:
                labels[ref.concept] = ref.surface
            introduced.setdefault(ref.concept, loc)
            if extraction.role in (Role.DEFINITION, Role.MECHANISM):
                explained.add(ref.concept)
                if (
                    ref.concept not in personas.concepts
                    and loc == introduced[ref.concept]
                    and (len(extraction.introduced) > 1 or not ref.named)
                ):
                    explanations[ref.concept] = sentence.text
        for hit in extraction.misconceptions:
            if hit.relation == "addresses":
                addressed.setdefault(hit.id, loc)
        for reader in step.personas:
            for cid in reader.reactivated:
                refreshed[reader.persona_id][cid] = loc
        if extraction.role in (Role.MECHANISM, Role.DEFINITION, Role.EXAMPLE, Role.CLAIM):
            claims = [c.strip() for c in extraction.claims if c.strip()]
            if claims and (extraction.role != Role.CLAIM or extraction.introduced):
                # Prefer a concluding explanation. Use a definition or demonstration
                # when the extraction has no mechanism. Keep the stated claim intact.
                rank = (Role.MECHANISM, Role.DEFINITION, Role.EXAMPLE, Role.CLAIM).index(
                    extraction.role
                )
                explanatory.append(
                    (
                        rank,
                        -len(locations),
                        sentence.section,
                        {"text": claims[-1], "source": sentence.text, **loc},
                    )
                )

    instructions, purpose, procedure_concepts = _procedure(steps, locations)
    takeaways = []
    covered = set()
    for _, _, section, item in sorted(explanatory):
        if purpose and item["sentence"] == purpose[0]["sentence"]:
            continue
        if section not in covered and all(t["text"] != item["text"] for t in takeaways):
            takeaways.append(item)
            covered.add(section)
        if len(takeaways) == (1 if instructions else 2):
            break

    def concept_item(cid, loc):
        entry = personas.concepts.get(cid)
        label = entry.label if entry and entry.label else labels.get(cid)
        return {"concept": cid, "text": label, **loc}

    headings = {f"heading-{s.id}": s for s in sections if s.span}
    outcomes = []
    for p in sorted(personas.personas, key=lambda p: p.id != personas.primary.id):
        state = states[p.id]
        prior = []
        learned = []
        for cid, loc in first_seen.items():
            start = p.overlay.get(cid, Mastery.UNKNOWN)
            end = state.level(cid)
            if start >= Mastery.OPERATIONAL:
                prior.append(concept_item(cid, loc) | {"level": int(start)})
            if end > start:
                example = end >= Mastery.OPERATIONAL
                where = demonstrated[cid] if example else introduced[cid]
                learned.append(
                    concept_item(cid, where)
                    | {
                        **(
                            {"explanation": explanations[cid]}
                            if not example and cid in explanations
                            else {}
                        ),
                        **(
                            {"example_use_only": True}
                            if instructions
                            and example
                            and cid not in introduced
                            and cid not in procedure_concepts
                            and cid not in personas.concepts
                            else {}
                        ),
                        "source": sources[where["sentence"]],
                        "from": int(start),
                        "to": int(end),
                        "evidence": "example" if example else "introduction",
                    }
                )
        # Lead with named concepts that the text both teaches and revisits.
        learned.sort(
            key=lambda item: (
                not bool(item["text"]),
                item["concept"] not in explained,
                item["concept"] not in introduced,
                -mentions[item["concept"]],
                item["line"],
            )
        )
        questions = []
        for q in state.open_questions:
            if q.opened_at in headings:
                section = headings[q.opened_at]
                loc = {"section": section.id, "line": index.position(section.span[0])[0]}
            else:
                loc = locations[q.opened_at]
            questions.append({"text": q.text, **loc})
        outcomes.append(
            {
                "reader": p.id,
                "primary": p.id == personas.primary.id,
                "instructions": instructions,
                "purpose": purpose,
                "takeaways": takeaways,
                "prior": prior,
                "learned": learned,
                "addressed": [
                    {"text": belief.text, **addressed[belief.id]}
                    for belief in p.misconceptions
                    if belief.id not in state.beliefs
                ],
                "reactivated": [concept_item(cid, loc) for cid, loc in refreshed[p.id].items()],
                "open_questions": questions,
            }
        )
    return outcomes
