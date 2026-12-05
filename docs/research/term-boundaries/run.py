"""Offline factorial replay. Writes private cards and unmasking data to separate directories."""

import argparse
import hashlib
import io
import json
import random
import re
import secrets
import tempfile
from contextlib import nullcontext, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint.cli import main
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from brainlint.splitter import split_source

WORD = re.compile(r"[^\W\d_][\w-]*", re.UNICODE)
QUOTE = re.compile(r'[`«“"]([^`»”"\n]+)[`»”"]')
CLAUSE = re.compile(r"[.;!?\n]|\b(?:but|however|whereas|но|однако|зато)\b", re.I)
NEG = re.compile(r"\b(?:unfamiliar|unknown|never|not|doesn't|hasn't|cannot|не|незнаком\w*)\b", re.I)
POS = re.compile(
    r"\b(?:know\w*|understand\w*|familiar|trained|recogniz\w*|зна\w*|понима\w*|знаком\w*|уме\w*)\b",
    re.I,
)
DEFINE = re.compile(
    r'^\s*[`»”"]?\s*(?:(?:means?|denotes?|is|are|означает|означают|это)\b|[—–])', re.I
)
ARMS = {
    "base": (False, False),
    "bind": (True, False),
    "eligible": (False, True),
    "both": (True, True),
}


def key(phrase):
    return " ".join(phrase.casefold().split())


def concept(phrase):
    return "t" + hashlib.sha256(key(phrase).encode()).hexdigest()[:16]


def sequences(text, limit=4):
    words = list(WORD.finditer(text))
    for i, first in enumerate(words):
        for last in words[i : i + limit]:
            span = text[first.start() : last.end()]
            if not re.fullmatch(r"[\w-]+(?:\s+[\w-]+)*", span):
                break
            yield first.start(), last.end(), span


def profile_prior(text):
    known, unknown = set(), set()
    for part in CLAUSE.split(text):
        neg, pos = NEG.search(part), POS.search(part)
        cue = neg or pos
        if cue:
            output = unknown if neg else known
            output.update(key(s) for _, _, s in sequences(part[cue.end() :]))
    return known - unknown, unknown


def extraction(text, profile, binding):
    spans = [(a, b) for a, b, s in sequences(text, 1) if len(s) >= 3]
    quoted = [m.span(1) for m in QUOTE.finditer(text)]
    if binding:
        licenses = {key(v) for _, _, v in sequences(profile)}
        spans.extend((a, b) for a, b, s in sequences(text) if " " in s and key(s) in licenses)
        spans.extend(quoted)
        selected = []
        for a, b in sorted(set(spans), key=lambda t: (t[0] - t[1], t[0])):
            if all(b <= x or a >= y for x, y in selected):
                selected.append((a, b))
        spans = selected
    else:
        spans.extend(quoted)
    row = {"used": [], "introduced": []}
    for a, b in sorted(set(spans)):
        s = text[a:b]
        field = "introduced" if DEFINE.match(text[b:]) else "used"
        row[field].append({"concept": concept(s), "surface": s, "named": True})
    return row


class Eligibility:
    def __init__(self, original, unknown):
        self.original = original
        self.unknown = unknown
        self.loaded_refs = original.loaded_refs

    def quote(self, ref, text):
        quote = self.original.quote(ref, text)
        if not quote and key(ref.surface) in self.unknown and ref.surface in text:
            return ref.surface
        return quote


def run_case(root, case, profile, binding, eligible):
    text, lang = case["text"], case["language"]
    source = root / "source.txt"
    source.write_text(text)
    known, unknown = profile_prior(profile)
    cfg = root / "config.json"
    cfg.write_text(
        json.dumps(
            {
                "lang": lang,
                "personas": [
                    {
                        "id": "reader",
                        "audience": "primary",
                        "stereotype": profile,
                        "goal": case["goal"],
                        "overlay": {concept(s): 2 for s in sorted(known)},
                        "load_ceiling": 3,
                        "informativeness_floor": 0,
                    }
                ],
            }
        )
    )
    _, sentences = split_source(make_source(str(source), text, "text"))
    rows = [{"text": s.text, "extraction": extraction(s.text, profile, binding)} for s in sentences]
    record = root / "replay.json"
    record.write_text(json.dumps({"extractions": rows}))
    old = RuleDecider.__init__

    def init(decider, *args, **kwargs):
        old(decider, *args, **kwargs)
        decider.terms = Eligibility(decider.terms, unknown)

    buf = io.StringIO()
    with (
        patch.object(RuleDecider, "__init__", init) if eligible else nullcontext(),
        redirect_stdout(buf),
    ):
        code = main(
            [
                "check",
                str(source),
                "--config",
                str(cfg),
                "--backend",
                "replay",
                "--fixtures",
                str(record),
                "--format",
                "json",
            ]
        )
    if code not in (0, 1):
        raise RuntimeError(code)
    diagnostics = json.loads(buf.getvalue())["diagnostics"]
    for d in diagnostics:
        del d["path"]
    return diagnostics, rows


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("panel", "handoff", "private"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.handoff.mkdir(parents=True, exist_ok=True)
    args.private.mkdir(parents=True, exist_ok=True)
    panel = json.loads(args.panel.read_bytes())
    cards, mappings, traces = {}, {}, {}
    rng = random.Random(secrets.randbits(128))
    with tempfile.TemporaryDirectory() as tmp:
        for cid, case in panel.items():
            for reader, profile in case["profiles"].items():
                rid = f"{cid}-{reader}"
                labels = list("ABCD")
                rng.shuffle(labels)
                mappings[rid] = dict(zip(labels, ARMS, strict=True))
                cards[rid], traces[rid] = {}, {}
                for label, arm in mappings[rid].items():
                    ds, rows = run_case(Path(tmp), case, profile, *ARMS[arm])
                    cards[rid][label] = ds
                    traces[rid][arm] = rows
                cards[rid] = dict(sorted(cards[rid].items()))
    write(args.private / "assignment.json", mappings)
    write(args.private / "rows.json", traces)
    write(args.handoff / "cards.json", cards)
