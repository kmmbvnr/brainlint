"""Plan first-encounter #268 profile items without the passage, future facts or annotations."""

from decisions import object_schema

PRIOR_PROMPT = """Estimate prior familiarity from this profile, without solving the task.
A term can be
known, recognized, unfamiliar, or unresolved. A proposition can be supported,
unfamiliar, or unresolved. Classify its scope as general, local, or uncertain. A
local fact cannot be an inferred prior. For every non-unresolved status give a
verbatim supporting quote from the stereotype, not the goal or a misconception.
Knowing a domain or term does not establish the exact proposition. Unmentioned
knowledge can be unresolved. Return one item per supplied ID; use an empty quote for
unresolved and an empty scope for terms."""


def first_encounters(extraction, sentence, reader, seen):
    items = []
    for ref in extraction.get("introduced", []) + extraction.get("used", []):
        surface = ref["surface"].strip()
        if (
            ref["concept"] not in reader.get("overlay", {})
            and surface
            and surface.casefold() in sentence.casefold()
        ):
            items.append(("term", surface))
    for pre in extraction.get("prerequisites", []):
        proposition = pre.get("proposition", "").strip()
        if proposition and pre["concept"] not in reader.get("overlay", {}):
            items.append(("proposition", proposition))
    new = []
    for key in items:
        if key not in seen:
            seen.add(key)
            new.append(key)
    return new


def context(reader, lang):
    return {
        "language": lang,
        "stereotype": reader["stereotype"],
        "goal": reader.get("goal", ""),
        "misconceptions": [m["text"] for m in reader.get("misconceptions", [])],
    }


def make_request(profile, items):
    import json

    fields = {"id": {"type": "integer"}}
    fields.update({k: {"type": "string"} for k in ("scope", "status", "quote")})
    payload = {
        "profile": profile,
        "items": [{"id": i, "kind": kind, "item": item} for i, (kind, item) in enumerate(items)],
    }
    return {
        "model": "gpt-6-luna",
        "reasoning": {"effort": "none"},
        "store": False,
        "service_tier": "default",
        "max_output_tokens": 900,
        "input": [
            {
                "role": "system",
                "content": PRIOR_PROMPT,
            },
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "prior_items",
                "strict": True,
                "schema": object_schema(
                    {"items": {"type": "array", "items": object_schema(fields)}}
                ),
            }
        },
    }


def entries(profile, items, result):
    by_id = {r["id"]: r for r in result}
    if len(by_id) != len(result) or set(by_id) != set(range(len(items))):
        raise ValueError("missing or duplicate prior id")
    output = []
    for i, (kind, item) in enumerate(items):
        row = by_id[i]
        status = row["status"]
        valid = (
            ("supported", "unfamiliar", "unresolved")
            if kind == "proposition"
            else ("known", "recognized", "unfamiliar", "unresolved")
        )
        if status not in valid or not row["quote"] or row["quote"] not in profile["stereotype"]:
            status = "unresolved"
        entry = {
            **profile,
            "kind": kind,
            "item": item,
            "status": status,
            "quote": row["quote"] if status != "unresolved" else "",
        }
        if kind == "proposition":
            scope = (
                row["scope"] if row["scope"] in ("general", "local", "uncertain") else "uncertain"
            )
            entry["scope"] = scope
            if scope != "general":
                entry.update(status="unresolved", quote="")
        output.append(entry)
    return output
