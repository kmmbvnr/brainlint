"""Output formats. ``format_text`` and ``format_json`` are Airlint's (D8)."""

from __future__ import annotations

import json
import textwrap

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


def format_reader_summary(results: list[LintResult]) -> str:
    """A bounded text view of the same outcomes exposed in JSON."""
    blocks = []
    for result in results:
        ru = result.summary["lang"] == "ru"
        readers = result.summary["reader_outcomes"]
        title = "Итог чтения" if ru else "Reader summary"
        lines = [f"{title} — {result.path}"]
        audience = [
            r["reader"] + ((" (основной)" if ru else " (primary)") if r["primary"] else "")
            for r in readers
        ]
        lines.append(("Читатели: " if ru else "Readers: ") + ", ".join(audience))
        sections = [
            ("takeaways", "What the text explains", "Что объясняет текст"),
            ("learned", "Modeled learning", "Что читатель мог усвоить"),
            ("prior", "Already familiar", "Уже знакомо"),
            ("reactivated", "Recalled after a gap", "Вернулся к понятию после перерыва"),
            ("addressed", "Beliefs the text addresses", "Какие заблуждения разбирает текст"),
            ("open_questions", "Still open", "Открытые вопросы"),
        ]
        for key, en_title, ru_title in sections:
            groups = {}
            for reader in readers:
                items = reader[key]
                visible = []
                for item in items:
                    if not item["text"]:
                        continue
                    prefix = ""
                    if key == "learned":
                        if item["evidence"] == "example":
                            prefix = "На примере: " if ru else "Worked example: "
                        else:
                            prefix = "Введено: " if ru else "Introduced: "
                    where = ("стр." if ru else "line") + f" {item['line']}"
                    excerpt = textwrap.shorten(item["text"], width=215, placeholder="…")
                    visible.append(f"{prefix}{excerpt} ({where})")
                    if len(visible) == 3:
                        break
                groups.setdefault((tuple(visible), len(items) - len(visible)), []).append(
                    reader["reader"]
                )
            if key not in ("learned", "open_questions") and all(not v and not n for v, n in groups):
                continue
            lines.extend(["", ru_title if ru else en_title])
            for (visible, omitted), ids in groups.items():
                if len(ids) != len(readers):
                    lines.append("  " + ", ".join(ids))
                if not visible and not omitted:
                    if key == "learned":
                        empty = (
                            "Изменений знаний не зафиксировано."
                            if ru
                            else "No modeled knowledge gain."
                        )
                    elif key == "open_questions":
                        empty = (
                            "Открытых вопросов не осталось." if ru else "No questions left open."
                        )
                    else:
                        empty = "Нет данных." if ru else "None recorded."
                    lines.append("  " + empty)
                for entry in visible:
                    lines.extend(
                        textwrap.wrap(
                            entry, width=78, initial_indent="  • ", subsequent_indent="    "
                        )
                    )
                if omitted:
                    lines.append(f"  Ещё: {omitted}" if ru else f"  {omitted} more")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + ("\n" if blocks else "")
