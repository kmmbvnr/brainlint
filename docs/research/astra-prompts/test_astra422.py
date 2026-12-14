"""Pure offline evidence and publication checks."""

import gzip
import json

from astra422 import ASK, DOCS, FORMAT, HEADER, HERE, A, B, C, request, verify
from paste422 import END, PLAIN, SAFE
from replayastra import ARCHIVE, READERS, audit, identifier, load, report


def test_copyable_prompts():
    verify()
    library = (HERE.parents[2] / "prompts" / "brainlint-prompts.md").read_text()
    for lang in ("en", "ru"):
        for body in ASK[lang]:
            assert body + "\n" + FORMAT in library
    for body in (PLAIN, SAFE):
        assert HEADER + "\n\n" + body + "\n" + END in library
    for k, text in DOCS.items():
        for arm, body in zip("ABC", (A, B, C), strict=True):
            message = request(k, arm)
            assert "<<<\n" + text + "\n>>>" in message and message.endswith(body)
    assert HEADER in library and "**Cut**" not in library


def test_panel():
    assert len(DOCS) == 6
    for k, s in DOCS.items():
        assert len(s.splitlines()) >= 600 and len(s.split()) >= 2400
        for r in READERS:
            for line, severity, reason in load(HERE / f"first{r}.json")[k]:
                assert s.splitlines()[line - 1].strip() and severity in (1, 2, 3) and reason.strip()


def test_archive_and_results():
    rows, costs = audit()
    assert len(json.loads(gzip.decompress(ARCHIVE.read_bytes()))) == 78
    assert report(rows, costs) == (HERE / "tables.md").read_text()
    for r in READERS:
        votes = load(HERE / f"votes{r}.json")
        reasons = load(HERE / f"why{r}.json")
        for (k, a), items in rows.items():
            for i in range(len(items)):
                key = identifier(r, k, a, i)
                if votes[k][key][1] == "H":
                    assert reasons[k][key].strip()
