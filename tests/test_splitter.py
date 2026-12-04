from __future__ import annotations

import pytest

from brainlint.lang import detect_language
from brainlint.splitter import load_document, split_text


def sentences(text: str, language: str = "en", markdown: bool = True) -> list[str]:
    return [s.text for s in split_text(text, language=language, markdown=markdown)[1]]


# --- Abbreviations ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Some languages, e.g. Python, use indentation.",
        "Some languages, e.g. Python and Go, are popular.",
        "It runs one thing at a time, i.e. One statement after another.",
        "Compare cf. Smith on this point.",
        "Ask Dr. Watson about it.",
        "See Fig. 3 for details.",
    ],
)
def test_english_abbreviations_do_not_split(text: str) -> None:
    assert sentences(text) == [text]


@pytest.mark.parametrize(
    "text",
    [
        "Это хеш-таблица, т. е. массив корзин.",
        "Это хеш-таблица, т.е. массив корзин.",
        "Ключ превращается в число, т. е. Python вызывает hash().",
        "Есть ключи, значения и т. д. в одной структуре.",
        "Есть ключи, значения и т.д. в одной структуре.",
        "Подробнее см. Рис. 3 ниже.",
        "Таблица растёт, напр. Вдвое.",
        "Это доказал А. С. Пушкин в своё время.",
    ],
)
def test_russian_abbreviations_do_not_split(text: str) -> None:
    assert sentences(text, "ru") == [text]


def test_sentence_final_etc_splits_before_capital() -> None:
    assert sentences("Keys, values, etc. Then the table grows.") == [
        "Keys, values, etc.",
        "Then the table grows.",
    ]
    assert sentences("Ключи, значения и т. д. Потом таблица растёт.", "ru") == [
        "Ключи, значения и т. д.",
        "Потом таблица растёт.",
    ]


def test_lone_capital_before_dot_still_ends_sentence() -> None:
    assert sentences("It was written in C. The compiler is old.") == [
        "It was written in C.",
        "The compiler is old.",
    ]


def test_terminators() -> None:
    assert sentences("Why? Because. Really! Fine… «Да». Next “quoted.” Last") == [
        "Why?",
        "Because.",
        "Really!",
        "Fine…",
        "«Да».",
        "Next “quoted.”",
        "Last",
    ]


def test_lowercase_continuation_does_not_split() -> None:
    assert sentences("Wait... and then it runs. Version 2.0 is out.") == [
        "Wait... and then it runs.",
        "Version 2.0 is out.",
    ]


def test_inline_code() -> None:
    assert sentences(
        "Call `obj.method()` first. Then it runs. Done. `fetch` returns a promise."
    ) == [
        "Call `obj.method()` first.",
        "Then it runs.",
        "Done.",
        "`fetch` returns a promise.",
    ]
    assert sentences("Use `a. B` here.") == ["Use `a. B` here."]


# --- Markdown structure ----------------------------------------------------------------------

MARKDOWN = """\
---
title: Front matter. Not prose.
---
Preamble sentence.

# Intro

First sentence. Second
sentence on two lines.

```python
x = 1. Not a sentence.
```

~~~
Also code. Skipped.
~~~

    indented code. Skipped.

- Item one. Item two
  continues here.
- Item three

1. Numbered item.

> Quoted one. Quoted
> two.

Setext title
------------

| cell. | Table. |
|-------|--------|

<!-- A comment. Skipped. -->

## Closing ##

***

Last one.
"""


def test_markdown_structure() -> None:
    sections, result = split_text(MARKDOWN, language="en", markdown=True)
    assert [(s.title, s.level) for s in sections] == [
        (None, 0),
        ("Intro", 1),
        ("Setext title", 2),
        ("Closing", 2),
    ]
    assert [(s.text, s.section) for s in result] == [
        ("Preamble sentence.", 0),
        ("First sentence.", 1),
        ("Second sentence on two lines.", 1),
        ("Item one.", 1),
        ("Item two continues here.", 1),
        ("Item three", 1),
        ("Numbered item.", 1),
        ("Quoted one.", 1),
        ("Quoted two.", 1),
        ("Last one.", 3),
    ]
    assert [s.id for s in result] == [f"s{i}" for i in range(1, 11)]


def test_spans_point_into_source() -> None:
    sections, result = split_text(MARKDOWN, language="en", markdown=True)
    for sentence in result:
        start, end = sentence.span
        raw = MARKDOWN[start:end]
        assert " ".join(raw.replace("\n>", " ").split()) == sentence.text
    for section in sections[1:]:
        start, end = section.span
        assert MARKDOWN[start:end] == section.title


def test_unclosed_fence_skips_to_end() -> None:
    assert sentences("Before.\n\n```\ncode. More.\n") == ["Before."]


def test_heading_text_is_not_a_sentence() -> None:
    assert sentences("# Title. With dot\n\nBody.") == ["Body."]


def test_plain_text_keeps_markdown_characters() -> None:
    text = "# Not a heading.\n\nSecond paragraph.\n"
    sections, result = split_text(text, language="en", markdown=False)
    assert len(sections) == 1
    assert [s.text for s in result] == ["# Not a heading.", "Second paragraph."]


def test_offsets_with_crlf_and_unicode() -> None:
    text = "Привет, мир. Ещё 😀 строка\r\nпродолжается.\r\n\r\nКонец."
    result = split_text(text, language="ru", markdown=False)[1]
    assert [text[s.span[0] : s.span[1]] for s in result] == [
        "Привет, мир.",
        "Ещё 😀 строка\r\nпродолжается.",
        "Конец.",
    ]
    assert result[1].text == "Ещё 😀 строка продолжается."


# --- Files -----------------------------------------------------------------------------------


def test_load_document_reads_without_newline_translation(tmp_path) -> None:
    path = tmp_path / "a.txt"
    path.write_bytes(b"One.\r\nTwo.\r\n")
    document = load_document(path)
    raw = path.read_bytes().decode()
    assert [raw[s.span[0] : s.span[1]] for s in document.sentences] == ["One.", "Two."]


def test_load_document_rejects_unknown_suffix(tmp_path) -> None:
    path = tmp_path / "a.rst"
    path.write_text("Text.", encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported file type"):
        load_document(path)


@pytest.mark.parametrize(
    ("path", "language", "count"),
    [("en/event-loop.md", "en", 10), ("ru/hash-table.md", "ru", 10)],
)
def test_examples(examples, path: str, language: str, count: int) -> None:
    document = load_document(examples / path)
    assert document.language == language
    assert len(document.sentences) == count
    source = (examples / path).read_text(encoding="utf-8")
    for sentence in document.sentences:
        start, end = sentence.span
        assert " ".join(source[start:end].split()) == sentence.text


def test_detect_language() -> None:
    assert detect_language("Хеш-таблица хранит пары, e.g. ключи.") == "ru"
    assert detect_language("A hash table stores pairs.") == "en"
    assert detect_language("") == "en"
