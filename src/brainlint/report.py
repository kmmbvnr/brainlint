"""Output formats. ``format_text`` and ``format_json`` are Airlint's (D8)."""

from __future__ import annotations

import json

from brainlint import __version__
from brainlint.diagnostics import LineIndex
from brainlint.linter import LintResult


def format_text(results: list[LintResult]) -> str:
    ru = {"info": "справка", "warning": "предупреждение", "error": "ошибка"}
    lines = []
    for result in results:
        for diagnostic in result.diagnostics:
            badge = diagnostic.severity
            if result.summary.get("lang") == "ru":
                badge = ru[badge]
            lines.append(
                f"{diagnostic.path}:{diagnostic.line}:{diagnostic.column}: "
                f"{diagnostic.rule_id} [{badge}] {diagnostic.message}"
            )
    return "\n".join(lines) + ("\n" if lines else "")


def format_json(results: list[LintResult]) -> str:
    payload = {
        "version": __version__,
        "diagnostics": [d.to_dict() for r in results for d in r.diagnostics],
        "texts": [{"path": r.path, "summary": r.summary} for r in results],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def format_explain(results: list[LintResult]) -> str:
    """Load timeline: one line per sentence, one column per persona.

    A cell is ``load/ceiling`` (distinct concepts the persona knows at level 0-1, against the
    persona's load ceiling) followed by ``!`` and the final rules raised for that persona.
    The primary persona is marked with ``*``.
    """
    out: list[str] = []
    for r in results:
        analysis = r.analysis
        if analysis is None:
            continue
        personas = analysis.personas
        out.append(f"== {r.path} (lang: {analysis.lang}, backend: {analysis.backend})")
        index = LineIndex(r.source_text)
        matrix = r.summary["personas"]["matrix"]
        findings = {row["sentence"]: row["rules"] for row in matrix}
        rows = []
        for step in analysis.steps:
            line, column = index.position(step.sentence.span[0])
            cells = []
            for p in step.personas:
                rules = ",".join(findings.get(step.sentence.id, {}).get(p.persona_id, []))
                over = "!" if rules else ""
                cells.append(f"{p.load}/{p.load_ceiling}{over} {rules}".rstrip())
            rows.append((f"{line}:{column}", cells, step.sentence.text))
        headers = [p.id + ("*" if p.id == personas.primary.id else "") for p in personas.personas]
        widths = [max([len(h), *(len(row[1][i]) for row in rows)]) for i, h in enumerate(headers)]
        pos_width = max([4, *(len(row[0]) for row in rows)])
        out.append(
            " ".join(
                [
                    "line".ljust(pos_width),
                    *(h.ljust(w) for h, w in zip(headers, widths, strict=True)),
                ]
            )
            + " sentence"
        )
        for position, cells, text in rows:
            columns = (c.ljust(w) for c, w in zip(cells, widths, strict=True))
            out.append(" ".join([position.ljust(pos_width), *columns, text]))
        if matrix:
            out.append("Советы по аудиториям" if analysis.lang == "ru" else "Advice by audience")
            for row in matrix:
                out.append(f"{r.path}:{row['line']}:{row['column']}: {row['advice']}")
    return "\n".join(out) + ("\n" if out else "")
