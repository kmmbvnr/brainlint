"""Text and JSON reports."""

from __future__ import annotations

import bisect
import json
from collections.abc import Iterable, Sequence
from typing import TextIO

from brainlint import __version__
from brainlint.model import Document, Persona
from brainlint.pipeline import SentenceResult


class LineIndex:
    """Convert character offsets to 1-based ``line:column``."""

    def __init__(self, text: str) -> None:
        self._starts = [0]
        for index, char in enumerate(text):
            if char == "\n" or (char == "\r" and text[index + 1 : index + 2] != "\n"):
                self._starts.append(index + 1)

    def position(self, offset: int) -> tuple[int, int]:
        line = bisect.bisect_right(self._starts, offset) - 1
        return line + 1, offset - self._starts[line] + 1


def write_text(
    out: TextIO,
    document: Document,
    personas: Sequence[Persona],
    results: Iterable[SentenceResult],
    source: str,
) -> int:
    """Print sentences and their findings as they are produced. Returns the finding count."""
    lines = LineIndex(source)
    ids = ", ".join(p.id for p in personas)
    out.write(
        f"{document.path}: {document.language}, {len(document.sentences)} sentences, "
        f"personas: {ids}\n"
    )
    sections = {section.id: section for section in document.sections}
    current_section = 0
    total = 0
    for result in results:
        sentence = result.sentence
        if sentence.section != current_section:
            current_section = sentence.section
            section = sections[current_section]
            out.write(f"\n{'#' * section.level} {section.title}\n")
        line, column = lines.position(sentence.span[0])
        out.write(f"{sentence.id:>4} {line}:{column}  {sentence.text}\n")
        for finding in result.findings:
            out.write(f"       ! {finding.persona_id}: {finding.code} - {finding.message}\n")
        total += len(result.findings)
        out.flush()
    out.write(f"\n{total} finding{'s' if total != 1 else ''}\n")
    return total


def build_json(
    document: Document, personas: Sequence[Persona], results: Iterable[SentenceResult]
) -> dict:
    sentences = []
    findings = []
    for result in results:
        sentences.append(
            {
                **result.sentence.model_dump(mode="json"),
                "extraction": result.extraction.model_dump(mode="json"),
            }
        )
        findings.extend(f.model_dump(mode="json") for f in result.findings)
    return {
        "brainlint": __version__,
        "file": document.path,
        "language": document.language,
        "personas": [{"id": p.id, "stereotype": p.stereotype} for p in personas],
        "sections": [s.model_dump(mode="json") for s in document.sections],
        "sentences": sentences,
        "findings": findings,
    }


def write_json(out: TextIO, report: dict) -> None:
    json.dump(report, out, ensure_ascii=False, indent=2)
    out.write("\n")
