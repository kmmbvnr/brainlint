"""Output formats. ``format_text`` and ``format_json`` are Airlint's (D8)."""

from __future__ import annotations

import json
import re
import shutil
import textwrap

from brainlint import __version__
from brainlint.diagnostics import LineIndex
from brainlint.divergence import advice_items
from brainlint.linter import LintResult

RU_SEVERITY = {"info": "справка", "warning": "предупреждение", "error": "ошибка"}


def format_text(results: list[LintResult]) -> str:
    lines = []
    for result in results:
        for diagnostic in result.diagnostics:
            badge = diagnostic.severity
            if result.summary.get("lang") == "ru":
                badge = RU_SEVERITY[badge]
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
    """Load timeline with attributed findings, adapted to terminal width.

    A cell is ``load/ceiling`` (distinct concepts the persona knows at level 0-1, against the
    persona's load ceiling) followed by ``!`` and the final rules raised for that persona.
    The primary persona is marked with ``*``.
    """
    width = shutil.get_terminal_size().columns
    out: list[str] = []
    for r in results:
        analysis = r.analysis
        if analysis is None:
            continue
        personas = analysis.personas
        header_meta = f"lang: {analysis.lang}, backend: {analysis.backend}"
        if analysis.decider == "luna":
            header_meta += ", decider: luna"
        out.extend(textwrap.wrap(f"== {r.path} ({header_meta})", width=width))
        index = LineIndex(r.source_text)
        matrix = r.summary["personas"]["matrix"]
        findings = {row["sentence"]: row["rules"] for row in matrix}
        rows = []
        for step in analysis.steps:
            line, column = index.position(step.sentence.span[0])
            cells = []
            for p in step.personas:
                rules = ",".join(findings.get(step.sentence.id, {}).get(p.persona_id, []))
                if analysis.decider == "luna":
                    cells.append(f"! {rules}" if rules else "ok")
                else:
                    over = "!" if rules else ""
                    cells.append(f"{p.load}/{p.load_ceiling}{over} {rules}".rstrip())
            rows.append((f"{line}:{column}", cells, step.sentence.text))
        headers = [p.id + ("*" if p.id == personas.primary.id else "") for p in personas.personas]
        widths = [max([len(h), *(len(row[1][i]) for row in rows)]) for i, h in enumerate(headers)]
        pos_width = max([4, *(len(row[0]) for row in rows)])
        prefix_width = pos_width + sum(widths) + len(headers) + 1
        if width - prefix_width >= 32:
            header = " ".join(h.ljust(w) for h, w in zip(headers, widths, strict=True))
            out.append(f"{'line':<{pos_width}} {header} sentence")
            for position, cells, sentence in rows:
                columns = " ".join(c.ljust(w) for c, w in zip(cells, widths, strict=True))
                out.extend(
                    textwrap.wrap(
                        sentence,
                        width=width,
                        initial_indent=f"{position:<{pos_width}} {columns} ",
                        subsequent_indent=" " * prefix_width,
                    )
                )
        else:
            for position, cells, sentence in rows:
                out.extend(
                    textwrap.wrap(f"{position}  {sentence}", width=width, subsequent_indent="  ")
                )
                groups = [f"{h} {c}" for h, c in zip(headers, cells, strict=True)]
                joined = "  ·  ".join(groups)
                for group in [joined] if len(joined) + 2 <= width else groups:
                    out.extend(
                        textwrap.wrap(
                            group, width=width, initial_indent="  ", subsequent_indent="    "
                        )
                    )
        if r.diagnostics:
            ru = analysis.lang == "ru"
            out.append("Советы по аудиториям" if ru else "Advice by audience")
            for diagnostic in r.diagnostics:
                severity = RU_SEVERITY[diagnostic.severity] if ru else diagnostic.severity
                readers = ", ".join(diagnostic.metrics.get("personas", personas.ids))
                out.extend(
                    textwrap.wrap(
                        f"{diagnostic.line}:{diagnostic.column}  {diagnostic.rule_id} "
                        f"[{severity}]  {readers}",
                        width=width,
                        subsequent_indent="  ",
                    )
                )
                # Replay fixtures may contain notes without structured rule evidence.
                notes = diagnostic.metrics.get("notes", {})
                for note in dict.fromkeys(notes.values()):
                    if note:
                        audience = ", ".join(reader for reader in notes if notes[reader] == note)
                        out.extend(
                            textwrap.wrap(
                                f"{audience}: {note}",
                                width=width,
                                initial_indent="  ",
                                subsequent_indent="  ",
                            )
                        )
                actions = advice_items(diagnostic, personas, analysis.lang)
                for action in actions or [diagnostic.message]:
                    out.extend(
                        textwrap.wrap(
                            action.removeprefix(f"{diagnostic.rule_id}: "),
                            width=width,
                            initial_indent="  ",
                            subsequent_indent="  ",
                        )
                    )
    return "\n".join(out) + ("\n" if out else "")


def _standalone_label(item, takeaways):
    """The terminal lists concepts; their full teaching sentences stay in JSON."""
    label = item["text"]
    if len(label.split()) > 8 or len(label) > 64:
        return False
    if re.match(
        r"^(?:it|they|he|she|this|that|these|those|он|она|оно|они|это|этот|эта|эти)\b",
        label,
        re.I,
    ):
        return False
    key = label.casefold().strip(" .!?…")
    return all(
        key != sentence.casefold().strip(" .!?…")
        for sentence in (item["source"], *(t["text"] for t in takeaways))
    )


def _detailed_items(reader, key):
    procedure = {
        "instructions": "instruction",
        "purpose": "purpose",
        "takeaways": "explanation",
        "connections": "connection",
        "illustrations": "illustrative_instruction",
    }
    if key in procedure:
        events = [e for e in reader["history"] if e["kind"] == procedure[key]]
        if key == "takeaways":
            selected = {item["sentence"] for item in reader["takeaways"]}
            return [*reader["takeaways"], *(e for e in events if e["sentence"] not in selected)]
        return events
    if key in {
        "evaluation",
        "method",
        "observations",
        "limits",
        "proposal",
        "later_method_context",
    }:
        return [e for e in reader["experiment_history"] if e["kind"] == key]
    return reader.get(key, [])


def _connection_basis(item, ru):
    basis = item.get("basis")
    line = item.get("support", {}).get("line")
    if basis == "example_assumption":
        return (
            f"Модель предполагает, что после примера в строке {line} "
            "читатель сможет применить это понятие."
            if ru
            else "The simulation assumed the concept became usable "
            f"from the example on line {line}."
        )
    if basis == "earlier_claim":
        return (
            f"Предпосылка сформулирована в строке {line}."
            if ru
            else f"The text states this premise on line {line}."
        )
    if basis == "profile_proposition":
        return (
            "Модель предполагает знание этой предпосылки по описанию читателя."
            if ru
            else "The profile prediction supports this particular premise."
        )
    if basis == "configured_prior":
        return (
            "Понятие входит в заданные начальные знания читателя."
            if ru
            else "The reader profile includes this concept in its starting knowledge."
        )
    if basis == "stated_in_text":
        return (
            "В разборе предпосылка отмечена как изложенная в тексте."
            if ru
            else "The extraction marks this premise as stated in the text."
        )
    return ""


def format_reader_summary(results: list[LintResult], *, detailed=False) -> str:
    """A bounded text view of the same outcomes exposed in JSON."""
    width = min(78, shutil.get_terminal_size().columns)
    blocks = []
    for result in results:
        ru = result.summary["lang"] == "ru"
        readers = result.summary["reader_outcomes"]
        title = "Итог чтения" if ru else "Reader summary"
        path = result.path
        if len(title) + 3 + len(path) > width:
            # Preserve the distinguishing end of long paths in the terminal header.
            room = max(1, width - len(title) - 4)
            path = "…" + path[-room:]
        lines = [f"{title} — {path}"]
        audience = [
            r["reader"] + ((" (основной)" if ru else " (primary)") if r["primary"] else "")
            for r in readers
        ]
        lines.append(("Читатели: " if ru else "Readers: ") + ", ".join(audience))
        sections = [
            ("instructions", "What to do", "Что сделать"),
            ("purpose", "Stated purpose", "Для чего это нужно"),
            ("evaluation", "What was tested", "Что проверяли"),
            ("method", "How it was tested", "Как проверяли"),
            ("observations", "Observed result", "Что получилось"),
            ("limits", "Limits of the evidence", "Границы вывода"),
            ("takeaways", "What the text explains", "Что объясняет текст"),
            ("learned", "Modeled learning", "Что читатель мог усвоить"),
            ("prior", "Already familiar", "Уже знакомо"),
            ("reactivated", "Recalled after a gap", "Вернулся к понятию после перерыва"),
            ("addressed", "Beliefs the text addresses", "Какие заблуждения разбирает текст"),
            ("reader_links", "Simulated gaps and repairs", "Возможные пробелы и пояснения"),
            ("open_questions", "Still open", "Открытые вопросы"),
        ]
        spans = {}
        if detailed and result.analysis:
            spans.update({step.sentence.id: step.sentence.span for step in result.analysis.steps})
            spans.update({s.id: s.span for s in result.analysis.sections if s.span})
            sections += [
                ("connections", "Connected premises", "Связанные предпосылки"),
                ("illustrations", "Illustrative instructions", "Инструкции внутри примеров"),
                ("proposal", "Proposed work", "Предложенная работа"),
                ("later_method_context", "Later method details", "Последующие уточнения метода"),
            ]
        for key, en_title, ru_title in sections:
            groups = {}
            for reader in readers:
                if key == "reader_links":
                    items = []
                    for event in reader["history"]:
                        if event["kind"] == "gap":
                            label = "Возможная предпосылка" if ru else "Possible premise"
                        elif event["kind"] == "repair":
                            label = "Позднее пояснение" if ru else "Later clarification"
                        else:
                            continue
                        items.append(
                            event
                            | {
                                "text": f"{label}: {event['premise']}"
                                + ("" if detailed else " — " + event["source"])
                            }
                        )
                elif detailed:
                    items = _detailed_items(reader, key)
                else:
                    items = reader.get(key, reader["experiment"].get(key, []))
                visible = []
                shown_labels = set()
                for item in items:
                    description = item.get("text") or item.get("premise") or item.get("source")
                    if detailed and not description:
                        description = item.get("concept")
                    if not description:
                        continue
                    prefix = ""
                    if key == "learned":
                        if not detailed and item.get("example_use_only"):
                            continue
                        label = description.casefold()
                        if not detailed and (
                            label in shown_labels
                            or not _standalone_label(item, reader["takeaways"])
                        ):
                            continue
                        shown_labels.add(label)
                        if detailed and (
                            not item["text"]
                            or item.get("example_use_only")
                            or not _standalone_label(item, reader["takeaways"])
                        ):
                            prefix = "Косвенное свидетельство: " if ru else "Incidental evidence: "
                        elif item["evidence"] == "example":
                            prefix = "На примере: " if ru else "Worked example: "
                        else:
                            prefix = "Введено: " if ru else "Introduced: "
                    where = ("стр." if ru else "line") + f" {item['line']}"
                    excerpt = (
                        description
                        if detailed
                        else textwrap.shorten(description, width=215, placeholder="…")
                    )
                    if detailed:
                        span = spans.get(item.get("sentence", item.get("section")))
                        if "start" in item and "end" in item:
                            span = item["start"], item["end"]
                        source = result.source_text[slice(*span)] if span else item.get("source")
                        if item.get("end_line", item["line"]) != item["line"]:
                            where += f"–{item['end_line']}"
                        if item.get("kind") == "repair" and (prior := spans.get(item["earlier"])):
                            earlier_line = LineIndex(result.source_text).position(prior[0])[0]
                            where += (", пробел на стр. " if ru else ", gap on line ") + str(
                                earlier_line
                            )
                        if source and source != excerpt:
                            excerpt += f" — «{source}»" if ru else f" — “{source}”"

                    entry = f"{prefix}{excerpt} ({where})"
                    if detailed and key == "connections" and (basis := _connection_basis(item, ru)):
                        entry += " " + basis
                    if detailed or entry not in visible:
                        visible.append(entry)
                    if not detailed and len(visible) == 3:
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
                    lines.append("  • " + entry)
                if omitted:
                    if key == "learned" and not visible:
                        lines.append(
                            f"  Данные об изменениях знаний — в JSON ({omitted})."
                            if ru
                            else f"  See JSON for learning evidence ({omitted} concepts)."
                        )
                    else:
                        lines.append(f"  Ещё: {omitted}" if ru else f"  {omitted} more")
        if not detailed:
            lines.extend(
                [
                    "",
                    "Все свидетельства: добавьте --explain."
                    if ru
                    else "For all evidence, add --explain.",
                ]
            )
        wrapped = []
        for line in lines:
            indent = "    " if line.startswith("  • ") and width > 4 else ""
            wrapped.extend(textwrap.wrap(line, width=width, subsequent_indent=indent) or [""])
        blocks.append("\n".join(wrapped))
    return "\n\n".join(blocks) + ("\n" if blocks else "")
