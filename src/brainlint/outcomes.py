"""Describe changes from each reader's starting overlay using the completed reading trace."""

from collections import Counter

from brainlint.models import Mastery, Role


def reader_outcomes(personas, states, steps, sections, index, histories):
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

    def concept_item(cid, loc):
        entry = personas.concepts.get(cid)
        label = entry.label if entry and entry.label else labels.get(cid)
        return {"concept": cid, "text": label, **loc}

    headings = {f"heading-{s.id}": s for s in sections if s.span}
    outcomes = []
    for p in sorted(personas.personas, key=lambda p: p.id != personas.primary.id):
        history = histories[p.id]
        instructions, purpose = history.compact()
        takeaways = []
        covered = set()
        ranks = ["mechanism", "definition", "example", "claim"]
        for e in sorted(
            (e for e in history.events if e["kind"] == "explanation"),
            key=lambda e: (ranks.index(e["role"]), -e["start"]),
        ):
            if e["section"] in covered or any(t["text"] == e["text"] for t in takeaways):
                continue
            takeaways.append({k: e[k] for k in ("text", "source", "sentence", "line")})
            covered.add(e["section"])
            if len(takeaways) == 2:
                break
        procedure_concepts = {cid for item in instructions for cid in item["concepts"]}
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
                "history": history.events,
                "instructions": instructions,
                "purpose": purpose,
                "takeaways": ([] if len(purpose) > 1 else takeaways[:1])
                if instructions
                else takeaways,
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
