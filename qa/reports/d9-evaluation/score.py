"""Pair archived ordinary findings with the frozen D9 marks. Run from any directory."""

import json
import tarfile
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[2] / "corpus/ai-docs"


def assign(candidates):
    """Maximum-cardinality matching, breaking ties by mark then finding order."""
    best = []

    def search(mark, pairs, used):
        nonlocal best
        if len(pairs) + len(candidates) - mark <= len(best):
            return
        if mark == len(candidates):
            best = pairs.copy()
            return
        for finding in candidates[mark]:
            if finding not in used:
                search(mark + 1, [*pairs, (mark + 1, finding)], used | {finding})
        search(mark + 1, pairs, used)

    search(0, [], set())
    return dict(best)


def quote_span(source, mark):
    start = sum(map(len, source.splitlines(keepends=True)[: mark["line"] - 1]))
    stop = source.find("\n", start)
    offset = source.find(mark["quote"], start)
    if offset < start or (stop >= 0 and offset > stop):
        raise ValueError(f"Could not anchor original mark at line {mark['line']}")
    return offset, offset + len(mark["quote"])


def evidence_spans(source, warning):
    start, end = warning["start"], warning["end"]
    if not 0 <= start < end <= len(source):
        raise ValueError(f"Invalid warning span at line {warning['line']}")
    segment = source[start:end]
    spans = []
    for items in warning.get("metrics", {}).get("evidence", {}).values():
        for item in items:
            quote = item.get("quote", "")
            pos = segment.find(quote) if quote else -1
            if pos >= 0 and segment.count(quote) == 1:
                spans.append((start + pos, start + pos + len(quote)))
    if not spans:
        # A passage-level finding can cover an entire section. Use only its
        # primary source line as a fallback, and flag this lower precision.
        spans.append((start, start + len(segment.split("\n", 1)[0])))
        return spans, True
    return spans, False


def measure(document, warnings, editorial, *, enabled=None):
    source = (CORPUS / document["document"]).read_text()
    anchors = [evidence_spans(source, w) for w in warnings]
    choices = {m: [] for m in ("rule_line", "overlap", "meaning")}
    if enabled is not None:
        choices["joint"] = []
    for i, mark in enumerate(document["marks"], 1):
        lo, hi = quote_span(source, mark)
        choices["rule_line"].append(
            [
                n
                for n, w in enumerate(warnings, 1)
                if w["rule_id"] == mark["rule"] and w["line"] == mark["line"]
            ]
        )
        choices["overlap"].append(
            [
                n
                for n, (spans, _) in enumerate(anchors, 1)
                if any(s < hi and lo < e for s, e in spans)
            ]
        )
        if enabled is not None:
            # Intersect candidates before assignment. Independent tie breaks can
            # otherwise discard a warning satisfying both constraints.
            choices["joint"].append(
                [
                    n
                    for n in choices["rule_line"][-1]
                    if mark["rule"] in enabled
                    and n in choices["overlap"][-1]
                    and not anchors[n - 1][1]
                ]
            )
        choices["meaning"].append(
            [n for n, row in enumerate(editorial, 1) if i in row.get("answers_marks", [])]
        )
    return {k: assign(v) for k, v in choices.items()}, [
        n for n, (_, fallback) in enumerate(anchors, 1) if fallback
    ]


def main():
    with tarfile.open(HERE / "runtime.tar.gz") as archive:
        runtime = {
            Path(member.name).stem: json.load(archive.extractfile(member))["diagnostics"]
            for member in archive
            if member.name.startswith("outputs/") and member.isfile()
        }
    opinions = json.loads((HERE / "adjudication.json").read_bytes())
    summary = {}
    for path in sorted((CORPUS / "annotations").glob("*.yaml")):
        doc = yaml.safe_load(path.read_bytes())
        ws = runtime[path.stem]
        rows = opinions[path.stem]["warnings"]
        if len(ws) != len(rows):
            raise ValueError(f"Unjudged findings for {path.stem}")
        matches, fallback = measure(doc, ws, rows)
        summary[path.stem] = {
            "marks": len(doc["marks"]),
            "findings": len(ws),
            **matches,
            "line_fallback_findings": fallback,
            "editorial": dict(Counter(row["verdict"] for row in rows)),
        }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
