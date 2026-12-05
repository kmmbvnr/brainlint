"""Offline comparator. Semantic fields and role assignments are supplied observations."""

import json
import sys
from pathlib import Path


def mentions(source, quote):
    return bool(isinstance(quote, str) and quote.strip() and quote in source)


def scope(frame, source):
    """Return normalized role -> value only when every declared anchor is present."""
    roles = {}
    for role, entry in frame["scope"].items():
        if not mentions(source, entry["quote"]) or not mentions(entry["quote"], entry["value"]):
            return None
        roles[role] = entry["value"]
    return roles


def decide(item):
    """Compare quote-only to grounded field and role agreement at the current prefix."""
    prefix, question, answer = item["prefix"], item["request"], item["candidate"]
    quoted = answer is not None and mentions(prefix, answer["quote"])
    if not quoted or not mentions(prefix, question["quote"]):
        return quoted, False
    required = scope(question, question["quote"])
    supplied = scope(answer, answer["quote"])
    supported = (
        required is not None
        and supplied is not None
        and bool(question["field"])
        and question["field"] == answer["field"]
        and mentions(question["quote"], question["field_quote"])
        and mentions(answer["quote"], answer["field_quote"])
        and mentions(answer["quote"], answer["value_quote"])
        and all(supplied.get(role) == value for role, value in required.items())
    )
    return quoted, supported


if __name__ == "__main__":
    samples = json.loads(Path(sys.argv[1]).read_text())
    for key, item in samples.items():
        print(key, *decide(item))
