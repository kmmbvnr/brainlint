"""Exercise client behavior on allowed example payloads without calling a model."""

import json
from itertools import product

finding = {"quote": "Friday", "reason": "No time given", "action": "Ask when"}
failure = {"status": "incomplete", "missing": ["Listener"]}


def client(payload, updated):
    result = json.loads(payload)
    if updated and isinstance(result, dict) and result.get("status") == "incomplete":
        return "incomplete"
    if isinstance(result, list) and all(
        isinstance(row, dict)
        and set(row) == {"quote", "reason", "action"}
        and all(isinstance(v, str) for v in row.values())
        for row in result
    ):
        return "findings" if result else "clean"
    return "invalid"


for payload, expected in [
    ("[]", ("clean", "clean")),
    (json.dumps([finding]), ("findings", "findings")),
    (json.dumps(failure), ("invalid", "incomplete")),
]:
    actual = tuple(client(payload, updated) for updated in (False, True))
    assert actual == expected
    print(payload, actual)

# Test exactly the two filter policies under the same relevance decision.
# Duplicate and rebuttal permit omission. Irrelevance requires omission.
for duplicate, rebutted, irrelevant in product((False, True), repeat=3):
    choices = {False, True} if duplicate or rebutted else {True}
    before = choices & ({False} if irrelevant else {True, False})
    after = {False} if irrelevant else choices
    if before != after:
        print("changed", duplicate, rebutted, irrelevant, before, after)
    assert before <= after
    if before:
        assert before == after

# A host may expose the full transcript or only the final message.
for delivery in ("transcript", "final"):
    for edit in ("Revised draft", "File summary"):
        messages = [json.dumps([finding]), edit]
        received = messages if delivery == "transcript" else messages[-1:]
        visible = messages[0] in received
        print(delivery, edit, "findings visible:", visible)
        assert visible == (delivery == "transcript")

# Partial findings survive a round trip without implying a complete review.
for survivor in ([], [finding]):
    payload = json.dumps({**failure, "partial_findings": survivor})
    assert client(payload, updated=True) == "incomplete"
    assert json.loads(payload)["partial_findings"] == survivor
