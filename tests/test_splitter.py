from __future__ import annotations

import pytest

from brainlint.lang import get_language
from brainlint.sources import make_source, read_source
from brainlint.splitter import split_source


def split(text: str, kind: str = "markdown"):
    return split_source(make_source("t", text, kind))


def sentences(text: str, kind: str = "markdown") -> list[str]:
    return [s.text for s in split(text, kind)[1]]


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
    assert sentences(text) == [text]


def test_sentence_final_etc_splits_before_capital() -> None:
    assert sentences("Keys, values, etc. Then the table grows.") == [
        "Keys, values, etc.",
        "Then the table grows.",
    ]
    assert sentences("Ключи, значения и т. д. Потом таблица растёт.") == [
        "Ключи, значения и т. д.",
        "Потом таблица растёт.",
    ]


def test_profiles_keep_their_own_abbreviations() -> None:
    assert get_language("en").ends_with_abbreviation("e.g.")
    assert not get_language("en").ends_with_abbreviation("т. е.")
    assert get_language("ru").ends_with_abbreviation("т. е.")
    assert get_language("ru").ends_with_abbreviation("т.е.")
    assert not get_language("ru").ends_with_abbreviation("кот. е.")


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


def test_inline_code_is_read_text() -> None:
    assert sentences(
        "Call `obj.method()` first. Then it runs. Done. `fetch` returns a promise."
    ) == [
        "Call `obj.method()` first.",
        "Then it runs.",
        "Done.",
        "`fetch` returns a promise.",
    ]
    assert sentences("Use `a. B` here.") == ["Use `a. B` here."]
    # Golden case en-06 s1: inline code with dots and semicolons, then the full stop.
    golden = "Create the settings once: `const settings = { retries: 3, timeout: 1000 };`."
    assert sentences(golden) == [golden]


def test_golden_dash_and_heading_traps() -> None:
    assert sentences("Обмен ключами Диффи — Хеллмана. Потом шифр.\n\n## Итог\n\nИтак, всё.") == [
        "Обмен ключами Диффи — Хеллмана.",
        "Потом шифр.",
        "Итак, всё.",
    ]


# --- Markdown structure (Airlint's masking) --------------------------------------------------

MARKDOWN = """\
---
title: Front matter. Not prose.
---
Preamble sentence.

# Intro

First sentence. Second
sentence on two lines. **Bold end.** After bold.

```python
x = 1. Not a sentence.
```

    indented code. Skipped.

- Item one. Item two
  continues here.
- Item three

1. Numbered item.

> Quoted one. Quoted
> two.

Setext title
------------

| Cell one. | Cell two. |
|-----------|-----------|

<!-- A comment. Skipped. -->

See [the docs](https://example.com/a.b). Visit https://example.org/x.y. Done.

## Closing ##

***

Last one.
"""


def test_markdown_structure() -> None:
    sections, result = split(MARKDOWN)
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
        ("**Bold end.**", 1),
        ("After bold.", 1),
        ("Item one.", 1),
        ("Item two continues here.", 1),
        ("Item three", 1),
        ("Numbered item.", 1),
        ("Quoted one.", 1),
        ("Quoted two.", 1),
        ("Cell one.", 2),
        ("Cell two.", 2),
        ("See [the docs](https://example.com/a.b).", 2),
        ("Visit https://example.org/x.y.", 2),
        ("Done.", 2),
        ("Last one.", 3),
    ]
    assert [s.id for s in result] == [f"s{i}" for i in range(1, len(result) + 1)]


def test_spans_point_into_source() -> None:
    sections, result = split(MARKDOWN)
    for sentence in result:
        start, end = sentence.span
        assert " ".join(MARKDOWN[start:end].replace("\n>", " ").split()) == sentence.text
    for section in sections[1:]:
        start, end = section.span
        assert MARKDOWN[start:end] == section.title


def test_heading_text_is_not_a_sentence() -> None:
    assert sentences("# Title. With dot\n\nBody.") == ["Body."]


def test_plain_text_keeps_markdown_characters() -> None:
    sections, result = split("# Not a heading.\n\nSecond paragraph.\n", kind="text")
    assert len(sections) == 1
    assert [s.text for s in result] == ["# Not a heading.", "Second paragraph."]


def test_offsets_with_crlf_and_unicode() -> None:
    text = "Привет, мир. Ещё 😀 строка\r\nпродолжается.\r\n\r\nКонец."
    result = split(text, kind="text")[1]
    assert [text[s.span[0] : s.span[1]] for s in result] == [
        "Привет, мир.",
        "Ещё 😀 строка\r\nпродолжается.",
        "Конец.",
    ]
    assert result[1].text == "Ещё 😀 строка продолжается."


def test_read_source_keeps_line_endings_and_drops_bom(tmp_path) -> None:
    path = tmp_path / "a.md"
    path.write_bytes("﻿One.\r\nTwo.\r\n".encode())
    source = read_source(str(path))
    assert source.text == "One.\r\nTwo.\r\n"
    assert [source.text[s.span[0] : s.span[1]] for s in split_source(source)[1]] == [
        "One.",
        "Two.",
    ]


@pytest.mark.parametrize("path", ["en/event-loop.md", "ru/hash-table.md"])
def test_examples_split(examples, path: str) -> None:
    source = read_source(str(examples / path))
    sections, result = split_source(source)
    assert len(result) == 10
    assert len(sections) == 4
    for sentence in result:
        start, end = sentence.span
        assert " ".join(source.text[start:end].split()) == sentence.text
