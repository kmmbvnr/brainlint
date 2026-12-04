import json

import pytest

from brainlint import cli
from brainlint.report import format_json, format_reader_summary
from tests.test_rule_decider import evaluate


def test_terminal_state_and_evidence():
    ref = {"concept": "new:token", "surface": "token"}
    result = evaluate(
        [
            (
                "Can we reuse a token?",
                {
                    "used": [ref, {"concept": "known", "surface": "reuse"}],
                    "questions_opened": [{"id": "q", "text": "Can we reuse a token?"}],
                },
            ),
            (
                "A token identifies a record.",
                {
                    "role": "definition",
                    "introduced": [ref],
                    "claims": ["A token identifies a record."],
                },
            ),
            ("Use this token to open a record.", {"role": "example", "used": [ref]}),
            (
                "Each token expires.",
                {
                    "used": [ref],
                    "role": "claim",
                    "questions_closed": ["q", "heading-1"],
                    "misconceptions": [{"id": "bug", "relation": "addresses"}],
                },
            ),
        ],
        heading="## What identifies a record?\n\n",
    )
    (model,) = result.analysis.reader_outcomes
    assert model == json.loads(format_json([result]))["texts"][0]["summary"]["reader_outcomes"][0]
    (learned,) = model["learned"]
    assert (learned["text"], learned["from"], learned["to"], learned["line"]) == ("token", 0, 2, 7)
    assert model["takeaways"] == [
        {
            "text": "A token identifies a record.",
            "source": "A token identifies a record.",
            "sentence": "s2",
            "line": 5,
        }
    ]
    assert model["open_questions"] == []
    assert model["addressed"][0]["line"] == 9
    assert model["prior"][0]["concept"] == "known"
    report = format_reader_summary([result])
    assert "new:token" not in report and "Worked example: token (line 7)" in report


def test_open_question_at_end_and_bare_mention():
    (model,) = evaluate(
        [
            (
                "What about tokens?",
                {
                    "used": [{"concept": "new:token", "surface": "tokens"}],
                    "questions_opened": [{"id": "q", "text": "What about tokens?"}],
                },
            ),
        ],
        heading="## Why read?\n\n",
    ).analysis.reader_outcomes
    assert model["learned"] == []
    assert [(q["text"], q["line"]) for q in model["open_questions"]] == [
        ("Why read?", 1),
        ("What about tokens?", 3),
    ]


@pytest.mark.parametrize(
    ("lang", "article", "title"),
    [
        ("en", "event-loop", "Reader summary"),
        ("ru", "hash-table", "Итог чтения"),
    ],
)
def test_standalone_outcome_matches_json(capsys, examples, lang, article, title):
    base = examples / lang
    args = [
        "check",
        str(base / (article + ".md")),
        "--config",
        str(base / "brainlint.yaml"),
        "--fixtures",
        str(base / "fixtures" / (article + ".json")),
        "--reader-summary",
    ]
    assert cli.main([*args, "--explain"]) == 1
    out = capsys.readouterr().out
    assert out.count(title) == 1 and "LOD003" not in out
    assert cli.main([*args, "--format", "json"]) == 1
    models = json.loads(capsys.readouterr().out)["texts"][0]["summary"]["reader_outcomes"]
    assert [m["reader"] for m in models] == ["target", "novice", "expert"]
    assert models[0]["takeaways"] and models[0]["learned"] != models[-1]["learned"]


@pytest.mark.parametrize("width", [48, 60, 78])
def test_empty_and_long_output(monkeypatch, width):
    monkeypatch.setenv("COLUMNS", str(width))
    empty = evaluate([])
    out = format_reader_summary([empty])
    assert "No modeled knowledge gain" in out and "No questions left open" in out
    claim = " ".join(["Long sentence"] * 80)
    rows = [
        (
            f"Token {n} has a name.",
            {
                "role": "definition",
                "claims": [claim],
                "introduced": [{"concept": f"term_{n}", "surface": f"Token {n}"}],
            },
        )
        for n in range(30)
    ]
    result = evaluate(rows)
    result.path = "/long-directory" * 9 + "/article.md"
    report = format_reader_summary([result])
    assert report.splitlines()[0].endswith("/article.md")
    assert "27 more" in report and "…" in report
    assert all(len(line) <= width for line in report.splitlines())
    assert len(result.analysis.reader_outcomes[0]["learned"]) == 30


@pytest.mark.parametrize(
    ("lang", "name", "pronoun", "sentence", "heading"),
    [
        (
            "en",
            "back pressure",
            "It",
            "It uses back pressure to slow the producer.",
            "Modeled learning",
        ),
        (
            "ru",
            "обратное давление",
            "Она",
            "Она применяет обратное давление для регулирования потока.",
            "Что читатель мог усвоить",
        ),
    ],
)
def test_learning_lists_labels_and_keeps_teaching_context(lang, name, pronoun, sentence, heading):
    result = evaluate(
        [
            (
                sentence,
                {
                    "role": "mechanism",
                    "introduced": [
                        {"concept": "pressure", "surface": name},
                        {"concept": "subject", "surface": pronoun},
                    ],
                    "claims": [sentence],
                },
            )
        ],
        overrides={"lang": lang},
    )
    (model,) = result.analysis.reader_outcomes
    report = format_reader_summary([result])
    learning = report.split(heading)[1]
    assert report.count(sentence) == 1
    assert name in learning and pronoun not in learning
    assert ("line 1" if lang == "en" else "стр. 1") in learning
    assert all(item["source"] == item["explanation"] == sentence for item in model["learned"])
    assert len(model["learned"]) == 2


@pytest.mark.parametrize(
    ("lang", "aim", "method", "result", "limit", "plan"),
    [
        (
            "en",
            "We tested whether a cover reduces evaporation.",
            "We measured two trays overnight.",
            "We observed less water loss in the covered tray.",
            "It is unclear whether this holds outdoors.",
            "We plan to test a thicker cover next.",
        ),
        (
            "ru",
            "Мы проверили, снизит ли крышка испарение.",
            "Мы сравнили два лотка за ночь.",
            "Мы обнаружили меньшие потери воды под крышкой.",
            "Неясно, сохранится ли эффект на улице.",
            "Мы планируем проверить другую крышку.",
        ),
    ],
)
def test_grounded_experiment_outcome(lang, aim, method, result, limit, plan, monkeypatch):
    monkeypatch.setenv("COLUMNS", "48")
    rows = [
        (s, {"role": role, "claims": [s]})
        for s, role in [
            (aim, "motivation"),
            (method, "claim"),
            (result, "claim"),
            (limit, "claim"),
            (plan, "mechanism"),
        ]
    ]
    report = evaluate(rows, overrides={"lang": lang})
    (model,) = json.loads(format_json([report]))["texts"][0]["summary"]["reader_outcomes"]
    evidence = model["experiment"]
    for key, expected, line in [
        ("evaluation", aim, 1),
        ("method", method, 3),
        ("observations", result, 5),
        ("limits", limit, 7),
    ]:
        (item,) = evidence[key]
        assert (item["text"], item["source"], item["line"]) == (expected, expected, line)
    text = format_reader_summary([report])
    assert max(map(len, text.splitlines())) <= 48
    assert result in " ".join(text.split()) and plan not in " ".join(text.split())


def test_inconclusive_experiment_does_not_promote_plan_or_inferred_questions():
    def claim(text):
        return text, {"role": "claim", "claims": [text]}

    rows = [
        claim(s)
        for s in [
            "We tested whether an insert prevents leaks.",
            "We measured two seals.",
            "The result was inconclusive.",
            "A new insert could yield better results.",
        ]
    ]
    rows[1][1]["questions_opened"] = [
        {"id": f"q{i}", "text": f"Inferred question {i}?"} for i in range(4)
    ]
    question = "Does the seal hold in winter?"
    rows.append(
        (
            question,
            {"role": "open_question", "questions_opened": [{"id": "winter", "text": question}]},
        )
    )
    report = evaluate(rows)
    (model,) = report.analysis.reader_outcomes
    assert model["experiment"]["observations"] == []
    assert model["experiment"]["limits"][0]["line"] == 5
    assert model["open_questions"][0]["text"] == question
    assert len(model["open_questions"]) == 5 and question in format_reader_summary([report])


def test_experiment_retains_prefix_gap_when_method_arrives_later():
    rows = [
        (s, {"role": "claim", "claims": [s]})
        for s in [
            "Our question was whether a pad reduces vibration.",
            "We observed less vibration.",
            "We measured two motors.",
            "In a future run the sample might be insufficient.",
        ]
    ]
    (prefix,) = evaluate(rows[:2]).analysis.reader_outcomes
    (full,) = evaluate(rows).analysis.reader_outcomes
    history = full["experiment_history"]
    assert prefix["experiment_history"] == history[:2]
    assert history[1]["methods_read"] == []
    assert history[1]["source"] == rows[1][0] and history[1]["line"] == 3
    assert history[3]["kind"] == "later_method_context" and history[3]["earlier"] == ["s2"]
    assert history[-1]["kind"] == "proposal" and full["experiment"]["limits"] == []
