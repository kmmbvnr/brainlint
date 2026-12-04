from brainlint.pipeline import _bibliography_span


def test_exact_title_in_second_entry_and_adjacent_note():
    title = "Can steel bend?"
    note = "How far can it bend?"
    text = f"[1] Metals — https://example.org/m\n[2] {title} — https://example.org/s. {note}"
    span = (0, len(text))
    at = text.index(title)
    assert _bibliography_span(text, span, title) == (at, at + len(title))
    assert _bibliography_span(text, span, note) is None
    ambiguous = f"[2] Notes on fatigue. {title}"
    assert _bibliography_span(ambiguous, (0, len(ambiguous)), title) is None
