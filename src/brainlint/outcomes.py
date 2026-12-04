"""Describe changes from each reader's starting overlay using the completed reading trace."""

from collections import Counter

from brainlint.models import Mastery, Role


def reader_outcomes(personas, states, steps, sections, index, experiments):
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

    takeaways = []
    covered = set()
    for _, _, section, item in sorted(explanatory):
        if section not in covered and all(t["text"] != item["text"] for t in takeaways):
            takeaways.append(item)
            covered.add(section)
        if len(takeaways) == 2:
            break

    # All readers encounter the same evaluation sentences. Per-reader prior levels
    # and links come from their individual sequential records.
    experiment = experiments[personas.primary.id].compact()
    definitions = {
        r.concept
        for step in steps
        if step.extraction.role == Role.DEFINITION
        for r in step.extraction.introduced
    }

    evidence_ids = {e["sentence"] for items in experiment.values() for e in items}
    focus = {
        cid
        for step in steps
        if step.sentence.id in evidence_ids
        for cid in step.extraction.concept_ids()
    }
    explicit_questions = {
        step.sentence.id for step in steps if step.extraction.role == Role.OPEN_QUESTION
    }

    if experiment:
        aim_id = experiment["evaluation"][0]["sentence"]
        aim = next(step.extraction for step in steps if step.sentence.id == aim_id)
        for ref in (*aim.introduced, *aim.used):
            if ref.named and ref.span:
                labels[ref.concept] = ref.surface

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
                bool(experiment)
                and not (
                    item["concept"] in definitions and item["text"] and item["text"][:1].isupper()
                ),
                bool(experiment) and item["concept"] not in focus,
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
        if experiment:
            # Prefer a question the author actually asks to one suggested by the extraction.
            questions.sort(
                key=lambda q: (
                    not sources.get(q.get("sentence"), "").rstrip().endswith("?"),
                    q.get("sentence") not in explicit_questions,
                )
            )
        outcomes.append(
            {
                "reader": p.id,
                "primary": p.id == personas.primary.id,
                "experiment": experiments[p.id].compact(),
                "experiment_history": experiments[p.id].events,
                "takeaways": takeaways if not experiment else [],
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
