"""Split Markdown and plain text into sections and sentences with stable character offsets.

The Markdown reader is line-based and deliberately small. It recognises what matters for
reading order: headings (section boundaries), paragraphs, list items, block quotes, and the
blocks a reader does not read as prose (fenced and indented code, front matter, tables, HTML
comments, thematic breaks). Inline markup stays in the sentence text; offsets always point into
the original source.

Language-specific knowledge (abbreviations) comes from :mod:`brainlint.lang`.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterator
from pathlib import Path

from brainlint.lang import LanguageProfile, detect_language, get_language
from brainlint.model import Document, Section, Sentence, Span

MARKDOWN_SUFFIXES = {".md", ".markdown"}
TEXT_SUFFIXES = {".txt"}

# --- Sentence boundaries inside one paragraph -----------------------------------------------

_TERMINATOR = re.compile(r"[.!?…]+")
_INLINE_CODE = re.compile(r"(`+)(.+?)\1", re.DOTALL)
_CLOSERS = "\"'”’»)]*_"
_OPENERS = "\"'“‘«([*_`"
_INITIAL = re.compile(r"(?<!\w)\w\.\Z")
_PREVIOUS_INITIAL = re.compile(r"(?<!\w)[^\W\d_]\.\s+\Z")


def _mask_inline_code(text: str) -> str:
    """Hide terminators inside inline code spans, keeping offsets unchanged."""

    def blank(match: re.Match[str]) -> str:
        ticks = match.group(1)
        return ticks + "\x00" * len(match.group(2)) + ticks

    return _INLINE_CODE.sub(blank, text)


def _is_initial(text: str, dot: int) -> bool:
    """True if ``text[dot]`` is a dot after a single capital letter, as in "А. С. Пушкин"."""
    if dot < 1 or dot >= len(text) or text[dot] != ".":
        return False
    return bool(_INITIAL.search(text, 0, dot + 1)) and text[dot - 1].isupper()


def _boundaries(text: str, profile: LanguageProfile) -> list[int]:
    """Return offsets in ``text`` where a new sentence starts (after the gap is skipped)."""
    masked = _mask_inline_code(text)
    n = len(text)
    bounds: list[int] = []
    for match in _TERMINATOR.finditer(masked):
        end = match.end()
        while end < n and text[end] in _CLOSERS:
            end += 1
        if end >= n or not text[end].isspace():
            continue
        start_next = end
        while start_next < n and text[start_next].isspace():
            start_next += 1
        if start_next >= n:
            continue
        first = start_next
        while first < n and text[first] in _OPENERS:
            first += 1
        next_char = text[first] if first < n else ""
        starts_with_code = "`" in text[start_next : first + 1]

        if next_char.islower() and not starts_with_code:
            continue
        if match.group() == ".":
            dot = match.start()
            if profile.ends_with_abbreviation(text[: dot + 1]):
                continue
            if _is_initial(text, dot) and (
                _is_initial(text, start_next + 1) or _PREVIOUS_INITIAL.search(text, 0, dot - 1)
            ):
                # Keep a run of initials together ("А. С. Пушкин"); a lone capital before a
                # dot still ends a sentence ("written in C. The compiler...").
                continue
        bounds.append(end)
    return bounds


def sentence_ranges(text: str, profile: LanguageProfile) -> list[Span]:
    """Split one paragraph into ``[start, end)`` ranges, trimmed of surrounding whitespace."""
    cuts = [0, *_boundaries(text, profile), len(text)]
    ranges: list[Span] = []
    for start, end in itertools.pairwise(cuts):
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        if any(ch.isalnum() for ch in text[start:end]):
            ranges.append((start, end))
    return ranges


# --- Line scanning ---------------------------------------------------------------------------

_LINE = re.compile(r"[^\r\n]*(?:\r\n|\r|\n|\Z)")


def _lines(text: str) -> Iterator[tuple[int, int]]:
    """Yield ``(start, content_end)`` for each line; ``content_end`` excludes the line break."""
    for match in _LINE.finditer(text):
        if match.start() == len(text):
            break
        start = match.start()
        end = match.end()
        while end > start and text[end - 1] in "\r\n":
            end -= 1
        yield start, end


def _trim(text: str, start: int, end: int) -> Span:
    while start < end and text[start] in " \t":
        start += 1
    while end > start and text[end - 1] in " \t":
        end -= 1
    return start, end


class _Builder:
    def __init__(self, text: str, profile: LanguageProfile) -> None:
        self.text = text
        self.profile = profile
        self.sections = [Section(id=0)]
        self.sentences: list[Sentence] = []

    def heading(self, span: Span, level: int) -> None:
        start, end = span
        title = " ".join(self.text[start:end].split())
        self.sections.append(
            Section(id=len(self.sections), title=title, level=level, span=(start, end))
        )

    def paragraph(self, segments: list[Span]) -> None:
        segments = [s for s in segments if s[1] > s[0]]
        if not segments:
            return
        joined: list[str] = []
        to_source: list[int] = []
        for index, (start, end) in enumerate(segments):
            if index:
                joined.append("\n")
                to_source.append(segments[index - 1][1] - 1)
            joined.append(self.text[start:end])
            to_source.extend(range(start, end))
        paragraph = "".join(joined)
        section = self.sections[-1].id
        for start, end in sentence_ranges(paragraph, self.profile):
            self.sentences.append(
                Sentence(
                    id=f"s{len(self.sentences) + 1}",
                    text=" ".join(paragraph[start:end].split()),
                    span=(to_source[start], to_source[end - 1] + 1),
                    section=section,
                )
            )


# --- Plain text ------------------------------------------------------------------------------


def _scan_text(text: str, out: _Builder) -> None:
    paragraph: list[Span] = []
    for start, end in _lines(text):
        span = _trim(text, start, end)
        if span[0] == span[1]:
            out.paragraph(paragraph)
            paragraph = []
        else:
            paragraph.append(span)
    out.paragraph(paragraph)


# --- Markdown --------------------------------------------------------------------------------

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_ATX = re.compile(r"^ {0,3}(#{1,6})(?=[ \t]|$)")
_ATX_CLOSE = re.compile(r"(?:^|[ \t]+)#+[ \t]*$")
_SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
_THEMATIC = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_LIST_ITEM = re.compile(r"[ \t]*(?:[-*+]|\d{1,9}[.)])(?:[ \t]+|$)")
_QUOTE = re.compile(r"[ \t]{0,3}>[ \t]?")
_TABLE_ROW = re.compile(r"^[ \t]*\|")
_FRONT_MATTER = re.compile(r"\A---[ \t]*\r?\n.*?^(?:---|\.\.\.)[ \t]*$", re.DOTALL | re.MULTILINE)


def _scan_markdown(text: str, out: _Builder) -> None:
    front = _FRONT_MATTER.match(text)
    skip_until = front.end() if front else 0

    paragraph: list[Span] = []
    plain = False  # paragraph may become a setext heading
    in_list = False
    fence: str | None = None
    in_comment = False

    def flush() -> None:
        nonlocal paragraph, plain
        out.paragraph(paragraph)
        paragraph = []
        plain = False

    for start, end in _lines(text):
        if start < skip_until:
            continue
        line = text[start:end]

        if fence is not None:
            stripped = line.strip()
            if stripped.startswith(fence) and set(stripped) == {fence[0]}:
                fence = None
            continue
        if in_comment:
            in_comment = "-->" not in line
            continue

        if not line.strip():
            flush()
            continue
        if fence_match := _FENCE.match(line):
            flush()
            fence = fence_match.group(1)
            continue
        if line.lstrip().startswith("<!--"):
            flush()
            in_comment = "-->" not in line
            continue
        if not paragraph and not in_list and (line.startswith("    ") or line.startswith("\t")):
            continue  # indented code block
        if atx := _ATX.match(line):
            flush()
            in_list = False
            title_start = start + atx.end()
            title = text[title_start:end]
            if close := _ATX_CLOSE.search(title):
                title = title[: close.start()]
            out.heading(_trim(text, title_start, title_start + len(title)), len(atx.group(1)))
            continue
        if setext := _SETEXT.match(line):
            if paragraph and plain:
                out.heading((paragraph[0][0], paragraph[-1][1]), 1 if "=" in setext.group(1) else 2)
                paragraph, plain = [], False
                continue
        if _THEMATIC.match(line):
            flush()
            in_list = False
            continue
        if _TABLE_ROW.match(line):
            flush()
            continue

        content_start = start
        in_quote = False
        while quote := _QUOTE.match(text, content_start, end):
            content_start = quote.end()
            in_quote = True
        if in_quote and not text[content_start:end].strip():
            flush()
            continue

        if item := _LIST_ITEM.match(text, content_start, end):
            flush()
            in_list = True
            paragraph = [_trim(text, item.end(), end)]
            continue

        if in_list and not paragraph and not line[:1].isspace() and not in_quote:
            in_list = False  # an unindented paragraph after a blank line ends the list
        if not paragraph:
            plain = not in_quote and not in_list
        paragraph.append(_trim(text, content_start, end))

    flush()


# --- Public API ------------------------------------------------------------------------------


def split_text(text: str, *, language: str, markdown: bool) -> tuple[list[Section], list[Sentence]]:
    """Split ``text`` into sections and sentences. ``language`` is a code such as ``"en"``."""
    builder = _Builder(text, get_language(language))
    if markdown:
        _scan_markdown(text, builder)
    else:
        _scan_text(text, builder)
    return builder.sections, builder.sentences


def read_source(path: str | Path) -> str:
    """Read a file so that offsets match its bytes-as-text exactly (no newline translation)."""
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def load_document(path: str | Path, language: str = "auto") -> Document:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in MARKDOWN_SUFFIXES | TEXT_SUFFIXES:
        supported = ", ".join(sorted(MARKDOWN_SUFFIXES | TEXT_SUFFIXES))
        raise ValueError(f"unsupported file type {suffix or '(none)'!r} (supported: {supported})")
    text = read_source(path)
    if language == "auto":
        language = detect_language(text)
    sections, sentences = split_text(text, language=language, markdown=suffix in MARKDOWN_SUFFIXES)
    return Document(path=str(path), language=language, sections=sections, sentences=sentences)
