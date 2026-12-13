"""Optional, read-only reporting of a pause repaired by a following sentence."""

from __future__ import annotations

import json

from brainlint.diagnostics import Diagnostic, LineIndex, Severity
from brainlint.goals import MODEL
from brainlint.reader_decider import match_key

RULES = {"LOD002", "LOD003", "REF001"}
QUESTIONS = {
    "interrupts": (
        "Does this reader need the missing information to understand or act at the current "
        "sentence? Exclude normal introductions, questions setting up answers, rhetorical "
        "questions, lead-ins to examples or lists, and deliberate previews."
    ),
    "first": (
        "Does the FIRST following sentence itself supply the specific missing explanation "
        "or referent? Mere repetition, related material or code elsewhere is insufficient."
    ),
    "second": (
        "Does the SECOND following sentence supply the specific missing explanation or referent "
        "that the first did not? Answer no if absent or if only a code block resolves it."
    ),
    "movable": (
        "Can the complete resolving sentence be moved verbatim just before the current sentence "
        "without breaking an antecedent, order of operations, logic, formatting or flow? "
        "Answer no if the resolver depends on the current or intervening sentence."
    ),
}


def _eligible(rule, scores, decider):
    thresholds = {
        "genuine_blocker": decider.gate_blocker,
        "not_already_covered": decider.gate_covered,
    }
    if rule == "LOD002":
        thresholds["edit_logically_sound"] = decider.gate_sound
    if rule == "LOD003":
        thresholds.update(
            edit_resolves_term=decider.gate_sound, edit_consistent_with_text=decider.gate_sound
        )
    resolved = scores.get("not_resolved_immediately")
    return (
        resolved is not None
        and resolved < decider.gate_resolved
        and all(scores.get(k) is not None and scores[k] >= v for k, v in thresholds.items())
    )


def _locate(goal, payload):
    # A combined lookahead veto alone cannot identify a particular sentence.
    data = {k: v for k, v in payload.items() if k != "candidate_finding"}
    data["immediate_next_sentences"] = data["immediate_next_sentences"][:2]
    data["difficulty"] = {k: v for k, v in payload["candidate_finding"].items() if k != "edit"}
    body = dict(
        model=MODEL,
        input=json.dumps(data, ensure_ascii=False, sort_keys=True),
        questions=[dict(type="predicate", name=k, instructions=v) for k, v in QUESTIONS.items()],
    )
    p = goal.answers(body, list(QUESTIONS), "resolution notice")
    if any(p[k] is None for k in ("interrupts", "first", "second")) or p["interrupts"] < 0.70:
        return None
    first, second = p["first"], p["second"]
    if first >= 0.70 and second < 0.50:
        offset = 0
    elif first < 0.50 and second >= 0.70 and len(data["immediate_next_sentences"]) == 2:
        offset = 1
    else:
        return None
    return offset, p["movable"] is not None and p["movable"] >= 0.90


def notices(steps, config, decider, records, source):
    groups = {}
    seen = set()
    for i, step in enumerate(steps):
        sent = step.sentence
        if sent.text.rstrip().rstrip('”»"’').endswith(("?", ":")):
            continue
        for reader in step.personas:
            pid = reader.persona_id
            decision = reader.decision
            for sig in decision.signals:
                if sig.rule_id == "LOD003":
                    seen.add((pid, sent.section, match_key(sig.quote)))
            for sig in decision.candidates:
                rule = sig.rule_id
                targets = decision.withdrawn.get(rule, [])
                if rule not in RULES or not targets or not config.rule(rule).enabled:
                    continue
                if rule == "LOD003" and (pid, sent.section, match_key(sig.quote)) in seen:
                    continue
                if i + 1 >= len(steps) or steps[i + 1].sentence.id != targets[0]:
                    continue
                # Link to the exact gate call in this run, including its persona.
                record = records.get((f"stage3 gate for {sent.id}, {pid}", rule))
                if not record:
                    continue
                payload, scores = record
                if not _eligible(rule, scores, decider):
                    continue
                location = _locate(decider.goal, payload)
                if location is None:
                    continue
                offset, move = location
                if offset >= len(targets):
                    continue
                repair = steps[i + 1 + offset].sentence
                if repair.id != targets[offset] or repair.section != sent.section:
                    continue
                move = move and not sent.protected_table_entry and not repair.protected_table_entry
                groups.setdefault((rule, sent.span, repair.span, move), []).append(pid)
    index = LineIndex(source.text)
    for (rule, span, repair, move), ids in groups.items():
        line, col = index.position(span[0])
        end_line, end_col = index.position(span[1])
        later, later_col = index.position(repair[0])
        ru = config.lang == "ru"
        people = ", ".join(ids)
        msg = (
            f"Читатель ({people}) останавливается на строке {line}, столбце {col}. "
            f"Пояснение на строке {later}, столбце {later_col}."
            if ru
            else f"Reader ({people}) pauses at line {line}, column {col}. "
            f"The explanation follows at line {later}, column {later_col}."
        )
        action = ""
        if move:
            action = (
                "Перенесите поясняющее предложение перед этим предложением."
                if ru
                else "Move the explaining sentence before this sentence."
            )
        yield Diagnostic(
            rule,
            Severity.INFO,
            (msg + " " + action).strip(),
            source.path,
            *span,
            line,
            col,
            end_line,
            end_col,
            dict(
                resolution_notice=True,
                personas=ids,
                resolution_line=later,
                resolution_column=later_col,
                resolution_span=repair,
                edit=action,
            ),
        )
