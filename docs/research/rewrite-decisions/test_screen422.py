from screen422 import BASE, summarize


def test_screen_counts():
    here = BASE / "rewrite-decisions"
    expected = (here / "screen.txt").read_text().splitlines()
    rows = []
    total = 0
    for name in ("matched-gaps", "reader-inputs", "repair-contract", "retained-state"):
        for (rule, lang), r in sorted(summarize(BASE / name).items()):
            assert r["n"] >= r["passed"] >= r["proposed"] >= r["hit"]
            if lang == "both":
                total += r["n"]
            rows.append(
                " ".join(map(str, [name, rule, lang, r["n"], r["passed"], r["proposed"], r["hit"]]))
            )
    assert total == 168 and rows == expected
