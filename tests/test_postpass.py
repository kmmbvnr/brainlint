from __future__ import annotations

import json

import pytest
import yaml

from brainlint import analyze_text, check_text, cli, load_config
from tests.test_rule_decider import evaluate


def ref(concept, surface=None):
    return {"concept": concept, "surface": surface or concept}


def rules(result, n=0):
    return result.analysis.steps[n].personas[0].rule_ids


@pytest.mark.parametrize("late, expected", [("ключ", []), ("порт", ["REF001"])])
def test_russian_reference_resolution_requires_matching_evidence(late, expected):
    cid = {"ключ": "key", "порт": "port"}[late]
    rows = [
        ("Введите этот ключ.", {"used": [ref("key", "этот ключ")]}),
        ("Продолжайте.", {}),
        (f"Вот {late}.", {"introduced": [ref(cid, late)]}),
    ]
    result = evaluate(rows, overrides={"lang": "ru"})
    assert rules(result) == expected
    if expected:
        assert "Для читателей target" in result.diagnostics[0].message
    else:
        assert result.analysis.steps[0].personas[0].decision.withdrawn["REF001"] == ["s3"]


def test_term_withdrawal_and_priority_after_example():
    rows = [
        ("Use a key and port.", {"used": [ref("key"), ref("port")]}),
        ("A key identifies a record.", {"introduced": [ref("key")]}),
        ("A port is an endpoint.", {"introduced": [ref("port")]}),
    ]
    config = {"concepts": {"known": "known", "key": "key", "port": "port"}}
    assert rules(evaluate(rows, overrides=config)) == ["LOD001"]
    partial = evaluate(rows, overrides={**config, "windows": {"late_resolution_sentences": 1}})
    assert rules(partial) == ["LOD003"]
    item = partial.diagnostics[0].metrics["evidence"]["target"][0]
    assert (item["object_id"], item["quote"]) == ("port", "port")
    for _, e in rows[1:]:
        e["role"] = "example"
    assert rules(evaluate(rows, overrides=config)) == []
    rows[2] = ("We continue.", {})
    assert rules(evaluate(rows, overrides=config)) == ["LOD003"]
    rows[0] = (rows[0][0], {"introduced": [ref("key"), ref("port")]})
    assert rules(evaluate(rows, overrides=config)) == ["LOD001"]


def test_only_related_late_question_withdraws_unmotivated_mechanism():
    first = ("The queue orders work.", {"role": "mechanism", "introduced": [ref("queue")]})

    def question(text):
        return text, {"role": "open_question", "questions_opened": [{"id": "q", "text": text}]}

    assert rules(evaluate([first, question("Why use a queue?")])) == []
    assert rules(evaluate([first, question("Why use a lock?")])) == ["QUD001"]
    assert rules(
        evaluate([first, ("Continue.", {}), ("Continue.", {}), question("Why use a queue?")])
    ) == ["QUD001"]


def test_redundancy_window_preserves_examples_and_uses_original_offsets():
    rows = [
        (t, {"role": role, "used": [ref("known", t.split()[0])]})
        for t, role in zip(
            ["Первое.", "Второе.", "Третье.", "Четвёртое.", "Пятое."],
            ["definition", "claim", "example", "analogy", "recap"],
            strict=True,
        )
    ]
    overrides = {
        "lang": "ru",
        "personas": [
            {
                "id": "target",
                "stereotype": "expert",
                "overlay": {"known": 3},
                "load_ceiling": 2,
                "informativeness_floor": 1,
            }
        ],
    }
    assert not evaluate(rows[:4], overrides=overrides).diagnostics
    result = evaluate(rows, heading="# Раздел\n\n", overrides=overrides)
    (d,) = result.diagnostics
    assert d.rule_id == "RED001" and "сворачиваемую" in d.message
    assert result.source_text[d.start : d.end] == "\n\n".join(t for t, _ in rows)
    assert d.metrics["related"] == ["s2", "s3", "s4", "s5"]


def test_question_heading_at_section_end_and_repeated_stack_crossings():
    rows = [(f"Шаг {i}.", {}) for i in range(5)]
    rows[1] = ("Где лежит ключ?", {})
    for n in (0, 1, 3):
        question = rows[n][0] if n == 1 else f"Вопрос {n}?"
        rows[n][1]["questions_opened"] = [{"id": f"q{n}", "text": question}]
    rows[2] = (
        "Запасной ключ лежит в шкафу.",
        {"questions_closed": ["q1"], "used": [{"concept": "key", "surface": "ключ"}]},
    )
    overrides = {"lang": "ru", "rules": {"QUD003": {"params": {"max_open_questions": 2}}}}
    result = evaluate(rows, heading="## Куда идти?\n\n", overrides=overrides)
    crossings = [d for d in result.diagnostics if d.rule_id == "QUD003"]
    assert [d.metrics["sentence"] for d in crossings] == ["s2", "s4"]
    unresolved = [d for d in result.diagnostics if d.rule_id == "QUD002"]
    assert all(d.line >= 3 for d in unresolved)
    assert any("Куда идти?" in d.message for d in unresolved)
    assert all("s5" in d.metrics["related"] for d in unresolved)
    assert not any(
        d.rule_id == "QUD002" for d in evaluate(rows[:4], overrides=overrides).diagnostics
    )


def test_cli_and_python_api_agree_on_extraction_only_recording(capsys, tmp_path):
    from tests.test_golden_fixtures import FIXTURES, GOLDEN

    case = yaml.safe_load((GOLDEN / "en-15-open-stack.yaml").read_text())
    settings = {
        "lang": "en",
        "personas": case["personas"],
        "concepts": case["concepts"],
        "rules": {"QUD003": {"enabled": True}},
        "llm": {"backend": "replay", "fixtures": str(FIXTURES / (case["id"] + ".json"))},
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(settings))
    article = GOLDEN / case["text"]
    assert cli.main(["check", str(article), "--format", "json", "--config", str(path)]) == 1
    cli_ds = json.loads(capsys.readouterr().out)["diagnostics"]
    config = load_config(str(path))
    text = article.read_text()
    analysis = analyze_text(text, config=config, kind="markdown")
    assert "QUD003" in analysis.steps[3].personas[0].rule_ids
    ds = check_text(text, config=config, kind="markdown")
    assert [(d.rule_id, d.start, d.end) for d in ds] == [
        (d["rule_id"], d["start"], d["end"]) for d in cli_ds
    ]
    assert next(d for d in ds if d.rule_id == "QUD003").metrics["personas"] == [
        "novice",
        "target",
        "expert",
    ]


@pytest.mark.parametrize(
    "lang,question,preview,other,local,unrelated,needed",
    [
        (
            "en",
            "Which other materials conduct heat?",
            "In a later chapter we examine other materials that conduct heat.",
            "Which tools measure temperature?",
            "In this section we examine other materials that conduct heat.",
            "Other materials conduct heat, but a later chapter will discuss tools.",
            "Identify which other materials conduct heat before choosing the liner.",
        ),
        (
            "ru",
            "Какие ещё материалы проводят ток?",
            "В следующей главе рассмотрим другие материалы, которые проводят ток.",
            "Какие приборы измеряют напряжение?",
            "В этой главе рассмотрим другие материалы, которые проводят ток.",
            "Другие материалы проводят ток, но в следующей главе мы обсудим приборы.",
            "Укажите, какие ещё материалы проводят ток, перед выбором проводника.",
        ),
    ],
)
@pytest.mark.parametrize("deferred", [False, True])
def test_only_deferred_comparison_is_exempt(
    lang, question, preview, other, local, unrelated, needed, deferred
):
    def check(text, *, needs_answer=False, deferred_quote=None):
        q_compare = {"id": "compare", "text": question}
        if deferred_quote is not None:
            q_compare["deferred_quote"] = deferred_quote
        qs = [q_compare, {"id": "tools", "text": other}]
        rows = [(f"Item {i}.", {"role": "claim"}) for i in range(4)]
        rows.append((text, {"role": "claim", "questions_opened": qs}))
        if needs_answer:
            rows.append((needed, {"role": "instruction"}))
        result = evaluate(rows, overrides={"lang": lang})
        assert {q["text"] for q in result.analysis.reader_outcomes[0]["open_questions"]} == {
            question,
            other,
        }
        return sum(
            s.rule_id == "QUD002" for s in result.analysis.steps[4].personas[0].decision.signals
        )

    if deferred:
        # Without explicit grounded deferral, untyped previews abstain from waiving QUD002.
        assert check(preview) == 2
        # With verbatim deferral evidence, only the deferred question is waived.
        assert check(preview, deferred_quote=preview) == 1
        # A fabricated quote not present in the sentence cannot waive QUD002.
        assert check(preview, deferred_quote="fabricated future pointer") == 2
        # Even when deferred, a later local instruction requiring the answer cancels the waiver.
        assert check(preview, needs_answer=True, deferred_quote=preview) == 2
        return
    assert check(local) == 2
    assert check(unrelated) == 2
    assert check(preview, needs_answer=True) == 2


@pytest.mark.parametrize("deferred", [False, True])
def test_named_preview_does_not_absorb_another_owner_or_question(deferred):
    rows = [
        (t, {})
        for t in ("Unroll the map.", "Check the margins.", "Open the ledger.", "Turn the page.")
    ]
    source = "The next chapter identifies its publisher, but first decide which scale to use."
    questions = [
        "Which publisher issued the map?",
        "Which publisher issued the atlas?",
        "Which scale should we use?",
    ]
    opened = [{"id": f"q{i}", "text": q} for i, q in enumerate(questions)]
    if deferred:
        opened[0]["deferred_quote"] = "The next chapter identifies its publisher"
    rows.append((source, {"questions_opened": opened}))
    result = evaluate(rows)
    (finding,) = [d for d in result.diagnostics if d.rule_id == "QUD002"]
    if deferred:
        assert questions[0] not in finding.message
        assert all(q in finding.message for q in questions[1:])
        return
    assert all(q in finding.message for q in questions)
    assert all(item["quote"] == source for item in finding.metrics["evidence"]["target"])


@pytest.mark.parametrize(
    ("lang", "preview", "question", "other", "quote", "local_step"),
    [
        (
            "en",
            "Appendix B compares compression ratios across codecs.",
            "Which compression ratios do the other codecs reach?",
            "Which port serves health checks?",
            "Appendix B compares compression ratios",
            "Check which compression ratios the other codecs reach before shipping.",
        ),
        (
            "ru",
            "В приложении Б мы сравним скорость архиваторов на больших файлах.",
            "Какова скорость архиваторов на больших файлах?",
            "Какой порт слушает сервис?",
            "В приложении Б мы сравним скорость архиваторов",
            "Проверьте скорость архиваторов на больших файлах перед запуском.",
        ),
    ],
)
def test_independent_grounded_deferral_and_local_override(
    lang, preview, question, other, quote, local_step
):
    base = [(f"Step {i}.", {"role": "claim"}) for i in range(4)]
    opened = [
        {"id": "q_def", "text": question, "deferred_quote": quote},
        {"id": "q_other", "text": other},
    ]
    res_deferred = evaluate(
        [*base, (preview, {"questions_opened": opened})], overrides={"lang": lang}
    )
    assert (
        sum(
            s.rule_id == "QUD002"
            for s in res_deferred.analysis.steps[4].personas[0].decision.signals
        )
        == 1
    )

    res_needed = evaluate(
        [*base, (preview, {"questions_opened": opened}), (local_step, {"role": "instruction"})],
        overrides={"lang": lang},
    )
    assert (
        sum(
            s.rule_id == "QUD002" for s in res_needed.analysis.steps[4].personas[0].decision.signals
        )
        == 2
    )


@pytest.mark.parametrize(
    "when,given,target,expected_window",
    [
        (3, "The pin moved.", "Close the cover.", False),
        (5, "The pin moved.", "Close the cover.", False),
        (0, "The pin moved.", "Close the cover.", True),
        (3, "The cover moved.", "Close the cover.", True),
        (3, "The pin moved.", "Close the tray.", True),
        (3, "Close the cover.", "Close the cover.", True),
    ],
)
def test_window_requires_an_ordered_quoted_dependency(when, given, target, expected_window):
    rows = [
        (text, {"role": "claim"})
        for text in (
            "Everything is ready.",
            "The pin moved.",
            "Everything is ready.",
            "Everything is ready.",
            "Everything is ready.",
        )
    ]
    dependency = {
        "concept": "known",
        "proposition": "Movement indicates readiness.",
        "given": given,
        "target": target,
        "stated_in_text": True,
    }
    consumer = ("Close the cover.", {"role": "instruction", "prerequisites": [dependency]})
    rows.insert(when, consumer)
    if when == 5:
        # A new concept ends the low-load run before the consumer.
        consumer[1]["introduced"] = [ref("new:cover", "cover")]
    config = {
        "personas": [
            {"id": "target", "stereotype": "reader", "load_ceiling": 3, "informativeness_floor": 1}
        ]
    }
    findings = evaluate(rows, overrides=config).diagnostics
    assert any(d.metrics.get("variant") == "window" for d in findings) == expected_window


def test_an_earlier_quotation_does_not_replace_the_actual_observation():
    question = 'Was "the hinge shifted" the phrase you heard?'
    move = "Move the case to the bench."
    texts = [
        question,
        "The clamp is set.",
        "The hinge shifted.",
        "The case is level.",
        "The bolts are dry.",
        move,
    ]
    rows = [(text, {"role": "claim"}) for text in texts]
    rows[0] = (
        question,
        {"role": "open_question", "questions_opened": [{"id": "q1", "text": question}]},
    )
    rows[-1][1]["prerequisites"] = [
        {
            "concept": "known",
            "given": "the hinge shifted",
            "target": move,
            "proposition": "A shift permits moving the case.",
            "stated_in_text": True,
        }
    ]
    # Put the question outside the five-step low-load run.
    rows[0][1]["introduced"] = [ref("new:phrase", "phrase")]
    result = evaluate(
        rows,
        overrides={
            "personas": [
                {
                    "id": "target",
                    "stereotype": "mechanic",
                    "load_ceiling": 4,
                    "informativeness_floor": 1,
                }
            ]
        },
    )
    assert not any(d.metrics.get("variant") == "window" for d in result.diagnostics)
