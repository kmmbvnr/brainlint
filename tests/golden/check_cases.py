"""Check the golden reference cases against the format in tests/golden/README.md.

Usage: uv run --with pyyaml python tests/golden/check_cases.py [DIR]

Checks structure only (fields, ids, rule ids, sentence text, windows); it does not run brainlint.
Exit code 0 when every case is valid, 1 otherwise.
"""

from __future__ import annotations

import pathlib
import re
import sys

import yaml

RULE_IDS = {
    "LOD001", "LOD002", "LOD003", "MEM001", "RED001", "RED002",
    "MIS001", "QUD001", "QUD002", "QUD003", "REF001",
}
VERDICTS = RULE_IDS | {"ok"}
ROLES = {
    "definition", "mechanism", "example", "analogy", "recap", "transition", "open_question",
    "filler", "instruction", "claim", "paraphrase", "motivation",
}
PERSONA_IDS = ["novice", "target", "expert"]
LEVELS = {0, 1, 2, 3}
ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def prose(md: str) -> str:
    """Return the passage without headings and fenced code, as one space-joined string.

    Headings and code blocks are read text but never sentences (D18), so sentence text must come
    from the prose between them.
    """
    kept: list[str] = []
    fence = ""
    for raw in md.splitlines():
        ln = raw.strip()
        if fence:
            if ln.startswith(fence):
                fence = ""
            continue
        if ln.startswith(("```", "~~~")):
            fence = ln[:3]
            continue
        if ln and not ln.startswith("#"):
            kept.append(ln)
    if fence:
        kept.append("<unclosed code fence>")
    return " ".join(kept)


def check_case(path: pathlib.Path) -> list[str]:
    errs: list[str] = []

    def err(msg: str) -> None:
        errs.append(f"{path.name}: {msg}")

    case = yaml.safe_load(path.read_text(encoding="utf-8"))
    if case.get("id") != path.stem:
        err(f"id {case.get('id')!r} does not match the file name")
    if case.get("language") not in ("en", "ru"):
        err(f"language {case.get('language')!r}")
    if not path.stem.startswith(f"{case.get('language')}-"):
        err("file name does not start with the language")
    if case.get("kind") not in ("target", "control"):
        err(f"kind {case.get('kind')!r}")
    if case.get("phenomenon") not in RULE_IDS:
        err(f"phenomenon {case.get('phenomenon')!r} is not a rule id")
    if not str(case.get("summary", "")).strip():
        err("empty summary")
    md_path = path.parent / str(case.get("text", ""))
    if not md_path.is_file():
        err(f"text file {case.get('text')!r} not found")
        return errs
    body = prose(md_path.read_text(encoding="utf-8"))

    # concepts: id -> {label, aliases?}
    concepts = case.get("concepts") or {}
    for cid, spec in concepts.items():
        if not ID_RE.match(cid):
            err(f"concept id {cid!r}")
        if not isinstance(spec, dict) or not str(spec.get("label", "")).strip():
            err(f"concept {cid}: needs {{label: ...}}")
            continue
        if set(spec) - {"label", "aliases"}:
            err(f"concept {cid}: unknown keys {sorted(set(spec) - {'label', 'aliases'})}")
        aliases = spec.get("aliases", [])
        if not isinstance(aliases, list) or not all(isinstance(a, str) and a for a in aliases):
            err(f"concept {cid}: aliases must be a list of strings")

    # personas
    personas = case.get("personas") or []
    ids = [p.get("id") for p in personas]
    if ids != PERSONA_IDS:
        err(f"persona ids {ids}, expected {PERSONA_IDS}")
    primary = [p.get("id") for p in personas if p.get("audience") == "primary"]
    if primary != ["target"]:
        err(f"audience: primary must be set on target only, found on {primary}")
    misconception_text: dict[str, str] = {}
    for p in personas:
        pid = p.get("id")
        for field in ("stereotype", "goal"):
            if not str(p.get(field, "")).strip():
                err(f"persona {pid}: empty {field}")
        if "audience" in p and p["audience"] != "primary":
            err(f"persona {pid}: audience {p['audience']!r}")
        overlay = p.get("overlay") or {}
        if set(overlay) != set(concepts):
            err(f"persona {pid}: overlay keys differ from concepts: "
                f"{sorted(set(overlay) ^ set(concepts))}")
        for cid, level in overlay.items():
            if level not in LEVELS:
                err(f"persona {pid}: level {level!r} for {cid}")
        for m in p.get("misconceptions") or []:
            if not isinstance(m, dict) or not ID_RE.match(str(m.get("id", ""))) \
                    or not str(m.get("text", "")).strip():
                err(f"persona {pid}: misconception must be {{id, text}}: {m!r}")
                continue
            seen = misconception_text.setdefault(m["id"], m["text"])
            if seen != m["text"]:
                err(f"misconception {m['id']}: different text in different personas")
        for field in ("load_ceiling", "informativeness_floor"):
            if not isinstance(p.get(field), int):
                err(f"persona {pid}: {field} must be an integer")

    # sentences
    sentences = case.get("sentences") or []
    pos = 0
    windows: dict[tuple, list[int]] = {}
    for i, s in enumerate(sentences, 1):
        n = s.get("n")
        if n != i:
            err(f"sentence {i}: n={n}")
        text = s.get("text", "")
        found = body.find(text, pos)
        if not text or found < 0:
            err(f"sentence {n}: text not found in {md_path.name} after the previous sentence")
        else:
            pos = found + len(text)
        if s.get("role") not in ROLES:
            err(f"sentence {n}: role {s.get('role')!r}")
        expect = s.get("expect") or {}
        if list(expect) != PERSONA_IDS:
            err(f"sentence {n}: expectations for {list(expect)}, expected {PERSONA_IDS}")
        for pid, e in expect.items():
            where = f"sentence {n} {pid}"
            if e.get("verdict") not in VERDICTS:
                err(f"{where}: verdict {e.get('verdict')!r}")
            if e.get("strict") not in ("hard", "soft"):
                err(f"{where}: strict {e.get('strict')!r}")
            if not str(e.get("why", "")).strip():
                err(f"{where}: empty why")
            if set(e) - {"verdict", "strict", "why", "window", "alternatives"}:
                err(f"{where}: unknown keys {sorted(set(e) - {'verdict', 'strict', 'why', 'window', 'alternatives'})}")
            for alt in e.get("alternatives", []):
                if alt not in RULE_IDS:
                    err(f"{where}: alternative {alt!r}")
            if e.get("alternatives") and e.get("verdict") == "ok":
                err(f"{where}: alternatives on an ok verdict")
            if "window" in e:
                w = e["window"]
                if not (isinstance(w, list) and len(w) == 2 and w[0] < w[1] and w[0] <= n <= w[1]):
                    err(f"{where}: bad window {w!r}")
                elif e.get("verdict") == "ok":
                    err(f"{where}: window on an ok verdict")
                else:
                    key = (pid, tuple(w), e["verdict"], e["strict"])
                    windows.setdefault(key, []).append(n)
    for (pid, (a, b), verdict, strict), ns in windows.items():
        if ns != list(range(a, b + 1)):
            err(f"{pid} {verdict} window [{a}, {b}] ({strict}) is not repeated on every "
                f"sentence it covers: {ns}")
    if not body[pos:].strip() == "":
        err("text after the last sentence is not covered by any sentence")
    return errs


def main(argv: list[str]) -> int:
    root = pathlib.Path(argv[1]) if len(argv) > 1 else pathlib.Path(__file__).parent
    cases = sorted(root.glob("*.yaml"))
    errs = [e for c in cases for e in check_case(c)]
    langs = {"en": 0, "ru": 0}
    for c in cases:
        langs[c.name[:2]] = langs.get(c.name[:2], 0) + 1
    for e in errs:
        print(e)
    print(f"{len(cases)} cases (en {langs['en']}, ru {langs['ru']}), {len(errs)} errors")
    return 1 if errs or not cases else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
