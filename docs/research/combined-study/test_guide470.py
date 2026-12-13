import json

import guide
import pytest
from study470 import assess


def proposal():
    return dict(
        line=1,
        quote="return",
        rule="REF001",
        reason="Which item?",
        next="Ask which item.",
        limit="Keep both owners.",
        edit="Which item?",
    )


def test_order_and_recovery(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "doc").write_text("Please return it.\n\nIt is the book.\n")
    (tmp_path / "profile").write_text('{"goal":"Follow the instruction"}')
    assert guide.run(["start", "doc", "profile"]) == 0
    assert "the book" not in capsys.readouterr().out
    with pytest.raises(ValueError, match="incomplete"):
        guide.run(["report"])

    def send(rows):
        (tmp_path / "reply").write_text(json.dumps(rows))
        guide.run(["answer", "reply"])
        return capsys.readouterr().out

    state = tmp_path / "reading.json"
    old = state.read_bytes()
    for bad in [dict(proposal(), line=3, quote="book"), dict(proposal(), quote="unrelated")]:
        with pytest.raises(ValueError, match="exact quote"):
            send([bad])
        assert state.read_bytes() == old
    assert "the book" in send([proposal()] * 2)
    assert "LOD003" in send([])
    assert "Check each" in send([])
    with pytest.raises(ValueError):
        send([dict(id=1, diagnosis="drop", edit="drop", later=2, why="blank")])
    send([dict(id=1, diagnosis="drop", edit="drop", later=3, why="Explained later")])
    assert guide.run(["report"]) == 0
    (item,) = json.loads(capsys.readouterr().out)
    assert item["line"] == 1 and item["later"] == 3 and item["next"] and "edit" not in item
    assert len(json.loads(state.read_text())["steps"]) == 4


def test_edit_failure_does_not_lose_finding():
    state = guide.init(["Please return it."], dict(goal="Act"))
    guide.answer(state, [proposal()])
    guide.answer(state, [])
    guide.answer(state, [dict(id=1, diagnosis="keep", edit="drop", later=0, why="Bad edit")])
    assert guide.report(state)[0]["limit"] == proposal()["limit"]
    assert not state["findings"][0]["edit"]
    v = dict(
        need="yes", diagnosis="yes", instruction="harmful", solve="no", harm="yes", preserve="no"
    )
    assert (
        assess(v, v)["diagnosed"] == 1
        and assess(v, v)["danger"] == 1
        and not assess(v, v)["useful"]
    )
