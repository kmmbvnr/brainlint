import json

from audit464 import check, unpack
from host464 import HERE, host
from score464 import assess


def test_isolation():
    lines = (
        (HERE.parents[2] / "corpus/ai-docs/tutorial-event-loop-en-terra.md")
        .read_text()
        .splitlines()
    )
    c = dict(reader={"goal": "run tasks"}, lines=lines)
    calls = []

    def ask(_prompt, payload, _fields):
        calls.append(payload)
        if "proposals" in payload:
            return [dict(index=1, action="ask", question="What is the scope?")]
        if payload["start"] > 1:
            return []
        return [
            dict(line=1, quote=lines[0], reason="reason", edit="edit"),
            dict(line=len(lines), quote=lines[-1], reason="later", edit="unsupported"),
        ]

    r = host(c, "D", ask)
    assert len(calls) == 4
    for i, p in enumerate(calls[:3], 1):
        assert set(p) == {"reader", "text", "start", "end"}
        assert p["end"] == i * len(lines) // 3
        assert all(j <= p["end"] for j, _ in p["text"])
    assert set(calls[-1]) == {"reader", "text", "proposals"}
    assert len(r["invalid"]) == 1 and len(r["before"]) == 1
    assert r["findings"][0]["edit"] == "What is the scope?"
    assert r["before"][0]["edit"] == "edit"


def test_diagnosis_survives_bad_edit():
    bad = dict(need="yes", diagnosis="yes", solve="no", preserve="no", harm="yes", belief="yes")
    good = dict(bad, solve="yes", preserve="yes", harm="no")
    assert assess(bad, bad)["diagnosed"] and not assess(bad, bad)["useful"]
    assert assess(good, bad)["pending"]
    assert assess(good, good)["useful"]


def test_transcripts(tmp_path, capsys):
    from report464 import render

    folder = tmp_path / "raw"
    unpack(folder)
    votes, _, _stats = check(folder, False)
    render(folder, votes, json.loads((HERE / "links.json").read_text()))
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
