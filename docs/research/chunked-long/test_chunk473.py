"""Offline unit tests and full archive replay for #473."""

import itertools
import json

import pytest
from chunk473 import answer, chunk_document, done, init, prompt, report, span
from replay473 import audit, unpack
from report473 import display
from study473 import DOCS, HERE, PROFILES, READERS, intact, load, marks, readings


def test_chunk_document_respects_code_fences():
    lines = (
        ["# Intro"]
        + [f"line {i}" for i in range(1, 120)]
        + ["```markdown", "## Not a heading inside code", "```"]
        + ["## Real section"]
        + [f"body {i}" for i in range(1, 130)]
    )
    chunks = chunk_document(lines)
    assert chunks[0][0] == 1
    assert chunks[-1][1] == len(lines)
    # Contiguous and non-overlapping
    for prev, nxt in itertools.pairwise(chunks):
        assert prev[1] + 1 == nxt[0]
    # Code fence line is never a chunk start
    fence_heading_line = lines.index("## Not a heading inside code") + 1
    assert all(lo != fence_heading_line for lo, _ in chunks)


def test_chunk_cli_validation_and_progression():
    text = (
        "# Part 1\nUse foo here.\n\n"
        + "\n".join(f"filler {i}" for i in range(130))
        + "\n## Part 2\nUse bar here.\n"
        + "\n".join(f"tail {i}" for i in range(60))
        + "\n"
    )
    s = init(text, dict(role="dev", goal="ship"), lang="en")
    assert len(s["chunks"]) >= 2
    assert not done(s)
    first_prompt = prompt(s)
    assert '"chunk":1' in first_prompt

    # Reject line outside current chunk
    with pytest.raises(ValueError, match="outside current chunk"):
        answer(s, [dict(line=len(s["lines"]), quote="bar", reason="r", action="a")])

    # Reject missing quote
    with pytest.raises(ValueError, match="appear exactly once"):
        answer(s, [dict(line=2, quote="not-there", reason="r", action="a")])

    # Accept valid finding on chunk 1
    answer(s, [dict(line=2, quote="foo", reason="undefined", action="define foo")])
    assert s["cursor"] == 1

    # Accept empty [] on remaining chunks
    while not done(s):
        answer(s, [])
    out = report(s)
    assert len(out) == 1 and out[0]["line"] == 2 and out[0]["quote"] == "foo"


def test_span_and_intact():
    text = "Начало\nкот кот\n🐾 кот\n"
    assert span(text, dict(line=2, quote="кот")) is None
    assert span(text, dict(line=3, quote="кот")) == [17, 20]
    ok, items = intact('[{"line":1,"quote":"a","reason":"why","action":"ask"},{"line":2}]')
    assert not ok and len(items) == 1


def test_panel_invariants():
    assert len(PROFILES) == 8
    for k in PROFILES:
        lines = DOCS[k].splitlines()
        assert len(lines) >= 500
        assert len(DOCS[k].split()) >= 2500
        assert marks(k)
        chunks = chunk_document(lines)
        assert len(chunks) >= 3
        assert chunks[0][0] == 1 and chunks[-1][1] == len(lines)
        for seed in READERS:
            clean = load(HERE / f"first{seed}.json")[k]["clean"]
            if clean:
                start, end = clean
                assert sum(bool(s.strip()) for s in lines[start - 1 : end]) >= 5


def test_offline_replay_matches_tables(tmp_path, capsys):
    folder = tmp_path / "raw"
    unpack(folder)
    votes, links, _, totals = audit(folder)
    assert sum(totals.values()) < 30.0
    assigned = list(readings(folder))
    assert len(assigned) == 72
    display(folder, votes, links)
    assert capsys.readouterr().out == (HERE / "tables.md").read_text(encoding="utf-8")
    # Every Arm C finding has exact round-tripping offsets
    for k, a, _, ok, fs in assigned:
        if a == "C" and ok:
            for f in fs:
                off = span(DOCS[k], f)
                assert off is not None and DOCS[k][slice(*off)] == f["quote"]
    assert json.loads((HERE / "profiles.json").read_text(encoding="utf-8")) == PROFILES
