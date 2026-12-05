"""Construct research-only reader decisions; transport and charging belong to the runner."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = {
    "LOD001": "too many interacting elements to integrate at this step",
    "LOD002": "a required prerequisite or connecting inference is unavailable",
    "LOD003": "an unfamiliar term is used as known",
    "MEM001": "a needed representation is no longer accessible without a reminder",
    "RED001": "an unnecessary repetition for this reader and task",
    "RED002": "material off the reader's goal",
    "MIS001": "an active misconception conflicts with this step",
    "REF001": "an unresolved reference to an entity or event",
    "QUD001": "information presented before its purpose is available",
    "QUD002": "a reader question is left unanswered at the end",
    "QUD003": "too many questions remain open simultaneously",
}
BASE = """Review the current step for this reader's stated goal. You have the prefix available
at this point, a shared extraction, explicit or inferred priors with provenance, and the
accepted state BEFORE the step. Decide whether a concrete editorial intervention at this step
would help. Return the first useful enabled rule, reason and smallest edit in the passage
language, or none. For an intervention quote an exact substring of the current step.
Respect the author's teaching move and the reader's explicit unknowns. Do not infer a local
fact from a reader's profession. Keep supplied facts even when no edit is needed. Propose
only source-anchored state updates, separating supplied facts, open questions, and explicit
resolutions. A question resolves only by linking its existing identifier to actual answer
evidence. Do not treat an open question as unanswered at document end unless end is signaled."""
TYPED = """Before choosing the edit identify the current clause's kind and required warrant.
For any inference identify the opposed or supporting evidence, owner, conditions, and direction.
Use the exact source span or a provenance-tagged prior. Mark missing evidence as unresolved.
Distinguish an unjustified conclusion from a justified step that this reader needs explained.
Accept stipulated facts. An action can express an inferred result."""
UPDATE_KEYS = ("kind", "id", "sentence", "quote")
KINDS = ("fact", "question", "resolution")
WARRANT_KEYS = (
    "kind",
    "warrant",
    "owner",
    "conditions",
    "direction",
    "source_sentence",
    "source_quote",
    "prior_id",
    "status",
)


def object_schema(fields):
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": fields,
        "required": list(fields),
    }


def request(arm, reader, prefix, current, observations, priors, state, enabled, at_end):
    if arm not in ("D", "E", "F"):
        raise ValueError(arm)
    txt = {"type": "string"}
    rules = {k: RULES[k] for k in enabled}
    update = object_schema(
        {k: {"type": "string", "enum": list(KINDS)} if k == "kind" else txt for k in UPDATE_KEYS}
    )
    relation = {k: txt for k in WARRANT_KEYS}
    fields = {}
    system = BASE
    if arm in ("E", "F"):
        system += "\n" + TYPED
        fields["relation"] = object_schema(relation)
    if arm == "F":
        examples = json.loads((HERE / "examples.json").read_text())["examples"]
        system += "\nIndependent demonstrations:\n" + json.dumps(examples, ensure_ascii=False)
    fields.update(
        rule={"type": "string", "enum": ["none", *rules]},
        quote=txt,
        reason=txt,
        edit=txt,
        updates={"type": "array", "items": update},
    )
    payload = {
        "reader": reader,
        "earlier": prefix,
        "current": current,
        "shared_observations": observations,
        "priors": priors,
        "accepted_before": dict(list(state.items())[-32:]),
        "omitted_state_entries": max(0, len(state) - 32),
        "enabled_rules": rules,
        "document_end": at_end,
    }
    return {
        "model": "gpt-6-luna",
        "reasoning": {"effort": "none"},
        "store": False,
        "input": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        "max_output_tokens": 900,
        "service_tier": "default",
        "text": {
            "format": {
                "type": "json_schema",
                "name": "reader_decision",
                "strict": True,
                "schema": object_schema(fields),
            }
        },
    }


def apply_updates(state, current, updates):
    """Only verbatim current evidence may add facts/questions or resolve an open question."""
    after = {k: dict(v) for k, v in state.items()}
    rejected = []
    for update in updates:
        kind, key = update["kind"], update["id"].strip()
        if (
            not key
            or update["sentence"] != current["id"]
            or not update["quote"].strip()
            or update["quote"] not in current["text"]
        ):
            rejected.append(update)
            continue
        previous = after.get(key)
        if kind == "resolution":
            valid = previous is not None and previous["kind"] == "question"
        else:
            valid = kind in ("fact", "question") and previous is None
        if valid:
            after[key] = dict(update)
            if previous is not None:
                after[key]["opened_at"] = previous["sentence"]
                after[key]["question"] = previous["quote"]
        else:
            rejected.append(update)
    return after, rejected


def validate_advice(result, current, prefix, enabled, priors):
    """Check addressability. The independent scorer still judges the meaning of the link."""
    if result["rule"] != "none":
        if result["rule"] not in enabled or not all(
            result[k].strip() for k in ("quote", "reason", "edit")
        ):
            return "unusable advice"
        if result["quote"] not in current["text"]:
            return "unanchored advice"
    relation = result.get("relation")
    if relation:
        sid = relation["source_sentence"]
        quote = relation["source_quote"]
        if sid or quote:
            sources = {s["id"]: s["text"] for s in [*prefix, current]}
            if not quote.strip() or sid not in sources or quote not in sources[sid]:
                return "unanchored relation"
        if relation["prior_id"] and relation["prior_id"] not in priors:
            return "unregistered prior"
    return None
