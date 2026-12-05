import json

import pytest

from brainlint import cli
from brainlint.report import format_json, format_reader_summary
from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    "check_closure",
    [
        False,
        pytest.param(
            True,
            marks=pytest.mark.xfail(
                strict=True,
                reason="#269: expiration claim does not answer the identity question",
            ),
        ),
    ],
)
def test_terminal_state_and_evidence(check_closure):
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
    if check_closure:
        assert model["open_questions"] == []
        return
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
    ("lang", "actions", "reason", "header"),
    [
        (
            "en",
            ["Mark the current water level.", "Read the mark after one minute."],
            "This helps you spot a slow leak.",
            "What to do",
        ),
        (
            "ru",
            ["Отметьте уровень воды.", "Сверьте уровень с отметкой через минуту."],
            "Так можно заметить медленную утечку.",
            "Что сделать",
        ),
    ],
)
def test_procedure_preserves_steps_and_stated_purpose(lang, actions, reason, header, monkeypatch):
    monkeypatch.setenv("COLUMNS", "48")
    rows = [(s, {"role": "instruction"}) for s in actions]
    rows.append((reason, {"role": "motivation", "claims": [reason]}))
    result = evaluate(rows, overrides={"lang": lang})
    (model,) = json.loads(format_json([result]))["texts"][0]["summary"]["reader_outcomes"]
    assert [(a["text"], a["line"]) for a in model["instructions"]] == list(
        zip(actions, [1, 3], strict=True)
    )
    (purpose,) = model["purpose"]
    assert (
        purpose["text"],
        purpose["source"],
        purpose["sentence"],
        purpose["line"],
        purpose["earlier"],
    ) == (reason, reason, "s3", 5, "s2")
    out = format_reader_summary([result])
    assert header in out and max(map(len, out.splitlines())) <= 48
    assert all(s in " ".join(out.split()) for s in [*actions, reason])


def test_descriptive_passage_preserves_explanation_and_open_question():
    result = evaluate(
        [
            (
                "Why do bands form?",
                {
                    "role": "open_question",
                    "questions_opened": [{"id": "q", "text": "Why do bands form?"}],
                },
            ),
            (
                "Minerals settle in layers.",
                {"role": "mechanism", "claims": ["Minerals settle in layers."]},
            ),
            ("See the chart:", {"role": "instruction"}),
        ]
    )
    (model,) = result.analysis.reader_outcomes
    assert not model["instructions"] and not model["purpose"]
    assert model["takeaways"][0]["text"] == "Minerals settle in layers."
    assert model["open_questions"][0]["text"] == "Why do bands form?"


def test_prefix_gap_repair_and_prior_are_reader_specific():
    premise = "The latch springs shut."
    missing = (
        "The lid therefore stays closed.",
        {
            "role": "claim",
            "claims": ["The lid stays closed."],
            "prerequisites": [
                {"concept": "latch", "proposition": premise, "stated_in_text": False}
            ],
        },
    )
    later = (premise, {"role": "definition", "claims": [premise]})
    readers = [
        {
            "id": cid,
            "stereotype": "reader",
            "overlay": {"latch": level},
            "load_ceiling": 3,
            "informativeness_floor": 0,
        }
        for cid, level in [("target", 0), ("expert", 2)]
    ]

    def histories(rows):
        return [
            o["history"]
            for o in evaluate(rows, overrides={"personas": readers}).analysis.reader_outcomes
        ]

    before, known = histories([missing])
    after, _ = histories([missing, later])
    assert after[: len(before)] == before
    (gap,) = [e for e in before if e["kind"] == "gap"]
    assert gap["start"] == 0 and gap["source"] == missing[0] and gap["prior_level"] == 0
    assert any(e["kind"] == "connection" and e["prior_level"] == 2 for e in known)
    (repair,) = [e for e in after if e["kind"] == "repair"]
    assert repair["earlier"] == gap["sentence"] and repair["line"] == 3
    supplied, _ = histories([later, missing])
    assert not any(e["kind"] == "gap" for e in supplied)


def test_action_rationale_prefix_and_quoted_transfer():
    rows = [
        ("Compare the two maps.", {"role": "instruction", "used": [{"concept": "map"}]}),
        ("Mark the conflicting route.", {"role": "instruction", "used": [{"concept": "map"}]}),
        (
            "This helps avoid a detour.",
            {"role": "motivation", "claims": ["Comparing the maps helps avoid a detour."]},
        ),
        ('"Select the blue marker."', {"role": "instruction"}),
    ]
    (prefix,) = evaluate(rows[:2]).analysis.reader_outcomes
    (full,) = evaluate(rows).analysis.reader_outcomes
    assert prefix["history"] == full["history"][: len(prefix["history"])]
    assert not prefix["purpose"] and full["purpose"][0]["earlier"] == "s2"
    assert [a["text"] for a in full["instructions"]] == [rows[0][0], rows[1][0]]


def test_explicit_fenced_prompt_is_read_before_next_prose():
    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.sources import make_source

    cue = "Ask the reviewer:"
    content = "List two routes.\nMark the blocked route."
    text = f"{cue}\n\n~~~\n{content}\n~~~\n"
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {"text": cue, "extraction": {"role": "instruction"}},
                {"text": "Save the route.", "extraction": {"role": "instruction"}},
            ]
        }
    )

    def model(source):
        return lint(
            make_source("routes.md", source, "markdown"), load_config(), ReplayExtractor(fixture)
        ).analysis.reader_outcomes[0]

    prefix = model(text)
    full = model(text + "\nSave the route.")
    assert full["history"][: len(prefix["history"])] == prefix["history"]
    (prompt,) = prefix["instructions"]
    assert text[prompt["start"] : prompt["end"]] == content
    assert (prompt["line"], prompt["end_line"]) == (4, 5)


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
@pytest.mark.parametrize(
    "typed",
    [
        True,
        pytest.param(
            False,
            marks=pytest.mark.xfail(
                strict=True,
                raises=(KeyError, IndexError),
                reason="#269: legacy extraction has no quoted experiment stage",
            ),
        ),
    ],
)
def test_grounded_experiment_outcome(lang, aim, method, result, limit, plan, monkeypatch, typed):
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
    if typed:
        for (text, extraction), stage in zip(
            rows, "evaluation method observations limits proposal".split(), strict=True
        ):
            extraction["experiment"] = {"stage": stage, "quote": text}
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


@pytest.mark.parametrize(
    "typed",
    [
        True,
        pytest.param(
            False,
            marks=pytest.mark.xfail(
                strict=True,
                raises=(KeyError, IndexError),
                reason="#269: legacy extraction has no quoted experiment stage",
            ),
        ),
    ],
)
def test_inconclusive_experiment_does_not_promote_plan_or_inferred_questions(typed):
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
    if typed:
        for (text, extraction), stage in zip(
            rows, "evaluation method limits proposal".split(), strict=False
        ):
            extraction["experiment"] = {"stage": stage, "quote": text}
    report = evaluate(rows)
    (model,) = report.analysis.reader_outcomes
    assert model["experiment"]["observations"] == []
    assert model["experiment"]["limits"][0]["line"] == 5
    assert model["open_questions"][0]["text"] == question
    assert len(model["open_questions"]) == 5 and question in format_reader_summary([report])


@pytest.mark.parametrize(
    "typed",
    [
        True,
        pytest.param(
            False,
            marks=pytest.mark.xfail(
                strict=True,
                raises=(KeyError, IndexError),
                reason="#269: legacy extraction has no quoted experiment stage",
            ),
        ),
    ],
)
def test_experiment_retains_prefix_gap_when_method_arrives_later(typed):
    rows = [
        (s, {"role": "claim", "claims": [s]})
        for s in [
            "Our question was whether a pad reduces vibration.",
            "We observed less vibration.",
            "We measured two motors.",
            "In a future run the sample might be insufficient.",
        ]
    ]
    if typed:
        for (text, extraction), stage in zip(
            rows, "evaluation observations method proposal".split(), strict=True
        ):
            extraction["experiment"] = {"stage": stage, "quote": text}
    (prefix,) = evaluate(rows[:2]).analysis.reader_outcomes
    (full,) = evaluate(rows).analysis.reader_outcomes
    history = full["experiment_history"]
    assert prefix["experiment_history"] == history[:2]
    assert history[1]["methods_read"] == []
    assert history[1]["source"] == rows[1][0] and history[1]["line"] == 3
    assert history[3]["kind"] == "later_method_context" and history[3]["earlier"] == ["s2"]
    assert history[-1]["kind"] == "proposal" and full["experiment"]["limits"] == []


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_detailed_evidence_is_complete_and_groups_by_all_entries(lang, monkeypatch):
    from copy import deepcopy

    monkeypatch.setenv("COLUMNS", "48")
    source = " ".join(["long source quotation"] * 15) + " finalword."
    result = evaluate([(source, {"role": "claim"})])
    result.summary["lang"] = lang
    first = result.summary["reader_outcomes"][0]
    first["open_questions"] = [
        {"text": f"Question {n}?", "sentence": "s1", "line": 1} for n in range(4)
    ]
    second = deepcopy(first)
    second.update(reader="other", primary=False)
    second["open_questions"][-1]["text"] = "Different fourth?"
    result.summary["reader_outcomes"] = [first, second]
    expanded = format_reader_summary([result], detailed=True)
    assert expanded.count("Question 0?") == 2
    assert "Question 3?" in expanded and "Different fourth?" in expanded
    assert "finalword." in expanded and "…" not in expanded
    assert max(map(len, expanded.splitlines())) <= 48
    assert "--explain" in format_reader_summary([result])


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_connected_premise_provenance_survives_later_mentions(lang):
    texts = {
        "en": (
            "The card shows the scale.",
            "Inspect the scale.",
            "The chart also shows the scale.",
            "Use the scale to read the offset.",
            "The offset depends on the scale.",
        ),
        "ru": (
            "На карточке показана шкала.",
            "Осмотрите шкалу.",
            "На схеме тоже показана шкала.",
            "Определите смещение по шкале.",
            "Смещение зависит от шкалы.",
        ),
    }
    first, mention, other_example, task, premise = texts[lang]
    ref = {"concept": "scale", "surface": "scale" if lang == "en" else "шкала"}
    task_row = (
        task,
        {
            "role": "instruction",
            "prerequisites": [
                {"concept": "scale", "proposition": premise, "stated_in_text": False}
            ],
        },
    )
    rows = [
        (first, {"role": "example", "used": [ref]}),
        (mention, {"role": "instruction", "used": [ref]}),
        (other_example, {"role": "example", "used": [ref]}),
        task_row,
    ]
    config = {
        "lang": lang,
        "personas": [
            {
                "id": name,
                "audience": "primary" if name == "novice" else "secondary",
                "stereotype": name,
                "overlay": {"scale": level},
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
            for name, level in [("novice", 0), ("experienced", 3)]
        ],
    }
    result = evaluate(rows, overrides=config)

    def connections(result):
        summary = json.loads(format_json([result]))["texts"][0]["summary"]
        return [
            next(e for e in reader["history"] if e["kind"] == "connection")
            for reader in summary["reader_outcomes"]
        ]

    novice, expert = connections(result)
    assert (novice["basis"], novice["prior_level"], novice["line"]) == ("example_assumption", 2, 7)
    support = novice["support"]
    assert (support["sentence"], support["line"], support["source"]) == ("s1", 1, first)
    assert result.source_text[support["start"] : support["end"]] == first
    assert (expert["basis"], expert["prior_level"]) == ("configured_prior", 3)
    assert "support" not in expert
    detailed = " ".join(format_reader_summary([result], detailed=True).split())
    assert (
        "from the example on line 1" if lang == "en" else "после примера в строке 1"
    ) in detailed
    assert ("starting knowledge" if lang == "en" else "начальные знания") in detailed
    compact = " ".join(format_reader_summary([result]).split())
    assert (
        "from the example on line 1" if lang == "en" else "после примера в строке 1"
    ) not in compact

    explicit = evaluate(
        [*rows[:2], (premise, {"role": "claim", "claims": [premise]}), task_row], overrides=config
    )
    for link in connections(explicit):
        assert (link["basis"], link["earlier"], link["support"]["line"]) == (
            "earlier_claim",
            "s3",
            5,
        )
        assert link["support"]["source"] == premise
    detailed = " ".join(format_reader_summary([explicit], detailed=True).split())
    assert (
        "states this premise on line 5" if lang == "en" else "сформулирована в строке 5"
    ) in detailed


@pytest.mark.parametrize(
    "closes,topic,line", [(True, "water", 5), (False, "water", 1), (True, "lamp", 1)]
)
def test_summary_prefers_an_explicit_answer_with_its_source(closes, topic, line):
    question = "Where does the water drain?"
    answer = "The water drains into the tank." if topic == "water" else "The lamp shines."
    rows = [
        (
            "The switch starts the pump.",
            {"role": "mechanism", "claims": ["The switch starts the pump."]},
        ),
        (
            question,
            {
                "role": "open_question",
                "used": [{"concept": "water", "surface": "water"}],
                "questions_opened": [{"id": "q", "text": question}],
            },
        ),
        (
            answer,
            {
                "role": "claim",
                "claims": [answer],
                "used": [{"concept": topic, "surface": topic}],
                "questions_closed": ["q"] if closes else [],
            },
        ),
    ]
    result = evaluate(rows)
    (reader,) = result.analysis.reader_outcomes
    expected = answer if line == 5 else rows[0][0]
    assert reader["takeaways"] == [
        dict(
            text=expected,
            source=expected,
            sentence="s3" if line == 5 else "s1",
            line=line,
        )
    ]
    for detailed in (False, True):
        summary = format_reader_summary([result], detailed=detailed)
        assert f"What the text explains\n  • {expected} (line {line})" in summary


@pytest.mark.parametrize(
    "answer,selected",
    [
        ("The courier crossed the border.", True),
        ("The courier waited beside the border.", False),
        ("The tower beside the border is empty.", False),
    ],
)
def test_closed_question_requires_the_requested_relation(answer, selected):
    question = "Did the courier cross the border?"
    ref = {"concept": "border", "surface": "border"}
    (reader,) = evaluate(
        [
            (
                question,
                {
                    "role": "open_question",
                    "used": [ref],
                    "questions_opened": [{"id": "q", "text": question}],
                },
            ),
            (
                answer,
                {"role": "claim", "claims": [answer], "used": [ref], "questions_closed": ["q"]},
            ),
        ]
    ).analysis.reader_outcomes
    assert [t["text"] for t in reader["takeaways"]] == ([answer] if selected else [])


def test_second_study_has_its_own_method_and_result():
    rows = []
    for text, stage in (
        ("We tested two coatings.", "evaluation"),
        ("We then tested two recording methods.", "evaluation"),
        ("We recorded six notes.", "method"),
        ("One note was lost.", "observations"),
    ):
        rows.append((text, {"role": "claim", "experiment": {"stage": stage, "quote": text}}))
    (reader,) = evaluate(rows).analysis.reader_outcomes
    assert [row["evaluation_at"] for row in reader["experiment_history"][2:]] == ["s2", "s2"]
    assert reader["experiment"]["evaluation"][0]["sentence"] == "s2"
