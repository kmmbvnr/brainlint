"""Rebuild requests without sending them. #422, standalone prompt pilot."""

import hashlib
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
sys.path.insert(0, str(HERE.parent / "chunked-long"))
from study473 import ASK, FORMAT, encode  # noqa: E402


def load(p):
    return json.loads(p.read_text())


PROFILES = load(HERE / "profiles.json")
DOCS = {k: (HERE / "sources" / k / "guide.txt").read_text() for k in PROFILES}
CHECKS = load(HERE / "checks.json")
HEADER, A, B, *RULES = re.findall(r"```text\n(.*?)\n```", (HERE / "original.md").read_text(), re.S)
C = (HERE / "candidate.txt").read_text().strip()
ARMS = "PQABC"
READERS = (363, 827)


def verify():
    for row in (HERE / "freeze.sha256").read_text().splitlines():
        h, p = row.split()
        assert hashlib.sha256((HERE / p).read_bytes()).hexdigest() == h, p


def paste(role, goal, doc, body, belief=""):
    values = iter([role, goal, belief, doc])
    return re.sub(r"<[^<>]*>", lambda m: next(values), HEADER) + "\n\n" + body


def request(k, a):
    profile = PROFILES[k]
    if a in "PQ":
        lines = [[i, t] for i, t in enumerate(DOCS[k].splitlines(), 1) if t.strip()]
        return (
            ASK[k[:2]]["PQ".index(a)]
            + "\n"
            + FORMAT
            + "\n"
            + encode(dict(reader=profile, lines=lines))
        )
    return paste(**profile, doc=DOCS[k], body={"A": A, "B": B, "C": C}[a])


def jobs():
    tasks = [(k + "-" + a, request(k, a), 7000) for k in PROFILES for a in ARMS]
    random.Random(477).shuffle(tasks)
    for (rule, case), body in zip(CHECKS.items(), RULES, strict=True):
        for i in range(2):
            prompt = paste(*case[:2], case[2 + i], body, *case[4:])
            if rule == "bonus":
                prompt = re.sub(r"<e.g., (.*?)>", r"\1", prompt)
            tasks.append((f"{rule}-{i}", prompt, 1500))
    return tasks


def cli_case(k):
    p = PROFILES[k]
    return dict(
        rst=k == "en1",
        lang=k[:2],
        lines=DOCS[k].splitlines(),
        reader=dict(stereotype=p["role"], prior=p["role"], goal=p["goal"], belief=""),
    )
