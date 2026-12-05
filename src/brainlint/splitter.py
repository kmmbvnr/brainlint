"""Split a :class:`~brainlint.sources.SourceText` into sections and sentences.

Masking is Airlint's (:mod:`brainlint.sources`): the splitter reads ``lint_text``, where code
blocks, front matter, HTML comments, link destinations, URLs and Markdown markers are blanked.
Inline code spans are blanked there too, but they are read text here (D18): they stay inside
sentences and never hide a terminator.

A sentence never crosses a Markdown block boundary. Heading blocks start sections and are not
sentences. In plain text, a blank line ends a paragraph.

Language-specific knowledge (abbreviations) comes from :mod:`brainlint.lang`.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterator

from brainlint.lang import LanguageProfile, splitting_profile
from brainlint.models import Section, Sentence, Span
from brainlint.sources import SourceText

_TERMINATOR = re.compile(r"[.!?…]+")
_CLOSERS = "\"'”’»)]*_"
_OPENERS = "\"'“‘«([*_"
_INITIAL = re.compile(r"(?<!\w)\w\.\Z")
_PREVIOUS_INITIAL = re.compile(r"(?<!\w)[^\W\d_]\.\s+\Z")
_NL = r"(?:\r\n|\r(?!\n)|\n)"  # a lone "\r" only when it is not the start of "\r\n"
_BLANK_LINE = re.compile(rf"{_NL}(?:[ \t]*{_NL})+")
# A standalone metadata field has a label and a compact value, e.g. a revision or date.
_FIELD = re.compile(r"[^\W\d_][\w -]*:[ \t]+\S+\Z")
_ATX = re.compile(r"[ \t]{0,3}(#{1,6})")
_LINE_BREAK = re.compile(r"\r\n|\r|\n")


class _Reader:
    """``lint_text`` with inline code counted as visible text."""

    def __init__(self, source: SourceText) -> None:
        self.rst = source.kind == "rst"
        self.text = source.text
        self.lint = source.lint_text
        self.code = bytearray(len(self.text))
        for start, end in source.code_spans:
            self.code[start:end] = b"\x01" * (end - start)

    def visible(self, i: int) -> bool:
        return bool(self.code[i]) or not self.lint[i].isspace()

    def trim(self, start: int, end: int) -> Span | None:
        while start < end and not self.visible(start):
            start += 1
        while end > start and not self.visible(end - 1):
            end -= 1
        return (start, end) if start < end else None


def _is_initial(lint: str, dot: int) -> bool:
    """True if ``lint[dot]`` is a dot after a single capital letter, as in "А. С. Пушкин"."""
    if dot < 1 or dot >= len(lint) or lint[dot] != ".":
        return False
    return bool(_INITIAL.search(lint, 0, dot + 1)) and lint[dot - 1].isupper()


def _cuts(reader: _Reader, start: int, end: int, profile: LanguageProfile) -> Iterator[int]:
    """Offsets in ``[start, end)`` where the next sentence starts."""
    lint = reader.lint
    for match in _TERMINATOR.finditer(lint, start, end):
        if reader.code[match.start()]:
            continue
        after = match.end()
        while after < end and lint[after] in _CLOSERS and not reader.code[after]:
            after += 1
        if after >= end or reader.visible(after):
            continue  # "3.14", "obj.method", "x.`code`": no gap after the terminator
        nxt = after
        while nxt < end and not reader.visible(nxt):
            nxt += 1
        if nxt >= end:
            continue
        first = nxt
        while first < end and lint[first] in _OPENERS and not reader.code[first]:
            first += 1
        if first >= end:
            continue
        starts_with_code = bool(reader.code[first])
        if not starts_with_code and lint[first].islower():
            continue
        if match.group() == ".":
            dot = match.start()
            if profile.ends_with_abbreviation(lint[max(start, dot - 40) : dot + 1]):
                continue
            if _is_initial(lint, dot) and (
                _is_initial(lint, nxt + 1) or _PREVIOUS_INITIAL.search(lint, start, dot - 1)
            ):
                # Keep a run of initials together ("А. С. Пушкин"); a lone capital before a
                # dot still ends a sentence ("written in C. The compiler...").
                continue
        yield nxt


def _sentence_text(reader: _Reader, start: int, end: int) -> str:
    """The original text, without the ``>`` and indentation that continue a block quote."""
    out: list[str] = []
    line_start = False
    for i in range(start, end):
        char = reader.text[i]
        if char in "\r\n":
            out.append(" ")
            line_start = True
            continue
        if line_start and char in " \t>" and not reader.visible(i):
            continue
        line_start = False
        if reader.rst and not char.isspace() and not reader.visible(i):
            continue
        out.append(char)
    rendered = " ".join("".join(out).split())
    return re.sub(r" +([.,;:!?])", r"\1", rendered) if reader.rst else rendered


class _Builder:
    def __init__(self, source: SourceText, profile: LanguageProfile) -> None:
        self.reader = _Reader(source)
        self.profile = profile
        self.link_spans = source.link_spans
        self.sections = [Section(id=0)]
        self.sentences: list[Sentence] = []

    def heading(self, start: int, end: int) -> None:
        span = self.reader.trim(start, end)
        if span is None:
            return
        text = self.reader.text
        line_start = max(text.rfind("\n", 0, span[0]), text.rfind("\r", 0, span[0])) + 1
        if atx := _ATX.match(text, line_start):
            level = len(atx.group(1))
        else:  # setext: the underline is on the next line
            underline = _LINE_BREAK.search(text, span[1])
            level = 1 if underline and text[underline.end() :].lstrip(" ").startswith("=") else 2
        self.sections.append(
            Section(
                id=len(self.sections),
                title=_sentence_text(self.reader, *span),
                level=level,
                span=span,
            )
        )

    def block(self, start: int, end: int, *, kind: str = "paragraph") -> None:
        reader = self.reader
        section = self.sections[-1].id
        cuts = [start, *_cuts(reader, start, end, self.profile), end]
        for a, b in itertools.pairwise(cuts):
            span = reader.trim(a, b)
            if span is None:
                continue
            s, e = span
            # Keep emphasis closed after the terminator ("**Done.**"), blanked in lint_text.
            while e < b and reader.text[e] in "*_" and not reader.lint[e].strip():
                e += 1
            if not any(reader.lint[i].isalnum() or reader.code[i] for i in range(s, e)):
                continue
            has_reference = reader.code.find(b"\x01", s, e) != -1 or any(
                lo < e and s < hi for lo, hi in self.link_spans
            )
            self.sentences.append(
                Sentence(
                    id=f"s{len(self.sentences) + 1}",
                    text=_sentence_text(reader, s, e),
                    span=(s, e),
                    section=section,
                    # Keep an anchor in each cell and preserve inline links and code.
                    protected_table_entry=kind == "table_cell" and (a == start or has_reference),
                    protected_sentence_cut=(
                        has_reference
                        or (kind == "list_item" and a == start)
                        or (a == start and b == end and bool(_FIELD.fullmatch(reader.text[s:e])))
                    ),
                )
            )


def split_source(
    source: SourceText, profile: LanguageProfile | None = None
) -> tuple[list[Section], list[Sentence]]:
    """Sections and sentences of ``source``, in reading order."""
    builder = _Builder(source, profile or splitting_profile())
    if source.kind in {"markdown", "rst"}:
        previous = 0
        for boundary in source.boundaries:
            if boundary.kind == "heading":
                builder.heading(previous, boundary.offset)
            else:
                builder.block(previous, boundary.offset, kind=boundary.kind)
            previous = boundary.offset
        builder.block(previous, len(source.text))
    else:
        previous = 0
        for gap in _BLANK_LINE.finditer(source.lint_text):
            builder.block(previous, gap.start())
            previous = gap.end()
        builder.block(previous, len(source.text))
    return builder.sections, builder.sentences
