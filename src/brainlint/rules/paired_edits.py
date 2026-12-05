"""A definition and a separate inference may both block the same step."""

from brainlint.models import Role
from brainlint.rules.messages import message


def paired_edit(step, reader, primary, profile, steps_by_id, repairs, index):
    if primary.rule_id not in ("LOD002", "LOD003"):
        return None
    if step.extraction.role not in (Role.INSTRUCTION, Role.CLAIM):
        return None
    candidates = {s.rule_id: s for s in reader.decision.candidates}
    term, reason = candidates.get("LOD003"), candidates.get("LOD002")
    if not term or not reason or not reason.detail or reason.detail.endswith("?"):
        return None
    if (
        len(term.concepts) != 1
        or term.object_id == reason.object_id
        or profile.overlay.get(term.object_id, 2) >= 2
        or not any(
            event["kind"] == "gap" and event["premise"].rstrip(".") == reason.detail
            for event in reader.reading_events
        )
    ):
        return None

    first_use = step.sentence.span[0]
    definition = None
    for sid in reader.decision.withdrawn.get("LOD003", ()):
        other = steps_by_id[sid]
        # A previously reported term is already covered at its earlier citation.
        if other.sentence.span[0] <= first_use:
            return None
        if other.extraction.role == Role.DEFINITION and any(
            ref.concept == term.object_id and ref.span for ref in other.extraction.introduced
        ):
            definition = other.sentence

    reason_line = repairs.get((reader.persona_id, step.sentence.id, reason.detail))
    definition_line = index.position(definition.span[0])[0] if definition else None
    # Separately sourced evidence distinguishes two changes from two labels
    # for one edit. A single later sentence can itself provide both.
    if definition_line and definition_line == reason_line:
        return None
    if not reason_line and not definition:
        # A cited observation and a distinct consequence can establish the
        # inference independently of a definition, even without a later repair.
        if not any(
            p.concept == reason.object_id
            and p.given
            and p.target
            and p.given != p.target
            and term.quote.casefold() in p.given.casefold()
            and p.target.casefold() in step.sentence.text.casefold()
            for p in step.extraction.prerequisites
        ):
            return None
    if primary.rule_id == "LOD003":
        return ("LOD002", reason.quote, reason.detail, reason_line)
    if definition is not None:
        return ("LOD003", term.quote, definition.text, definition_line)
    return None


def edit_message(lang, rule, readers, quote, detail, line):
    if rule == "LOD003" and line is not None:
        audience = ", ".join(readers)
        if lang == "ru":
            return (
                f"Для читателей {audience} перенесите определение «{quote}» "
                f"из строки {line} к первому употреблению: {detail}"
            )
        return (
            f"For {audience} readers, move the definition of “{quote}” "
            f"from line {line} to its first use: {detail}"
        )
    return message(lang, rule, readers, quote, detail, [], repair_line=line)
