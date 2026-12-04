"""Engineering controls for the isolated #235 comparator."""

from scripts.task_evidence import fields, task_state


def test_reference_domains_only_include_their_own_prefix_values():
    schema = fields({"code": "catalog code"}, {"s1": "Read the endpoints."})
    assert schema["id"]["enum"] == ["", "code"]
    assert schema["support"]["enum"] == schema["repairs"]["enum"] == ["", "s1"]


def test_rejected_teaching_cannot_generate_a_missing_mapping_edit():
    raw = {"id": "code", "availability": "missing", "support": ""}
    rejected = {"s1": ("invalid", "")}
    assert task_state(raw, [], rejected) == "unknown"
    assert task_state(raw, ["code"], rejected) == "prior"
    other = {"s1": ("teaches", "span")}
    assert task_state(raw, [], other) == "missing"
    cites = {**raw, "availability": "supplied", "support": "s1"}
    assert task_state(cites, [], other) == "unknown"
    assert task_state(cites, [], {"s1": ("teaches", "code")}) == "supported"
