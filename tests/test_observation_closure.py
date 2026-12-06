import pytest

from tests.test_rule_decider import evaluate


@pytest.mark.parametrize(
    ("question", "answer", "evidence", "closed"),
    [
        (
            "How can I tell the filter is blocked?",
            "Blockage means the filter resists flow.",
            "",
            False,
        ),
        (
            "How can I tell the filter is blocked?",
            "A red indicator means the filter is blocked.",
            "A red indicator means the filter is blocked.",
            True,
        ),
        (
            "How can I tell the filter is blocked?",
            "A blue indicator shows when the door is open.",
            "",
            False,
        ),
        (
            "What does blockage mean?",
            "Blockage means the filter resists flow.",
            "Blockage means the filter resists flow.",
            True,
        ),
        (
            "Как определить, что фильтр забит?",
            "Индикатор мигает, если фильтр забит.",
            "Индикатор мигает, если фильтр забит.",
            True,
        ),
    ],
)
def test_definition_answers_requested_information(question, answer, evidence, closed):
    # Without explicit extract-v5 answer evidence, bare questions_closed abstains.
    untyped = evaluate(
        [
            (
                question,
                {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]},
            ),
            (answer, {"role": "definition", "questions_closed": ["q"]}),
        ]
    )
    assert untyped.analysis.reader_outcomes[0]["open_questions"]

    # With verbatim grounded answer evidence, only answers to the requested info close.
    answers = [{"question_id": "q", "evidence": evidence}] if evidence else []
    typed = evaluate(
        [
            (
                question,
                {"role": "open_question", "questions_opened": [{"id": "q", "text": question}]},
            ),
            (answer, {"role": "definition", "answers": answers}),
        ]
    )
    assert (not typed.analysis.reader_outcomes[0]["open_questions"]) is closed


@pytest.mark.parametrize(
    ("answer", "evidence", "closed"),
    [
        ("The tray light flashes when the room door opens.", "", False),
        (
            "A yellow light flashes only when the tray is seated.",
            "A yellow light flashes only when the tray is seated.",
            True,
        ),
    ],
)
def test_carrier_of_indicator_is_distinct_from_indicated_condition(answer, evidence, closed):
    question = "How can we tell whether the tray is seated?"
    base = [
        ("The tray slides into the cabinet.", {"role": "claim"}),
        ("Its rear stop is concealed.", {"role": "claim"}),
        ("The cabinet stays shut.", {"role": "claim"}),
        (
            question,
            {"role": "open_question", "questions_opened": [{"id": "s4.q1", "text": question}]},
        ),
    ]
    untyped = evaluate([*base, (answer, {"role": "claim", "questions_closed": ["s4.q1"]})])
    assert untyped.analysis.reader_outcomes[0]["open_questions"]

    answers = [{"question_id": "s4.q1", "evidence": evidence}] if evidence else []
    result = evaluate([*base, (answer, {"role": "claim", "answers": answers})])
    assert (not result.analysis.reader_outcomes[0]["open_questions"]) is closed
    assert [d.line for d in result.diagnostics if d.rule_id == "QUD002"] == ([] if closed else [7])


@pytest.mark.parametrize(
    ("lang", "question", "answer", "evidence", "closed"),
    [
        (
            "en",
            "How do you verify the seal before shipping?",
            "Pull the latch once; a firm click confirms the seal.",
            "a firm click confirms the seal",
            True,
        ),
        (
            "en",
            "How do you verify the seal before shipping?",
            "Pull the latch once; a firm click confirms the seal.",
            "fabricated quote not in text",
            False,
        ),
        (
            "ru",
            "Как проверить герметичность перед отправкой?",
            "Потяните защёлку: чёткий щелчок подтверждает герметичность.",
            "чёткий щелчок подтверждает герметичность",
            True,
        ),
        (
            "ru",
            "Как проверить герметичность перед отправкой?",
            "Коробки складывают на верхнюю полку.",
            "",
            False,
        ),
    ],
)
def test_grounded_answers_close_questions_in_en_and_ru(lang, question, answer, evidence, closed):
    filler = (
        ("Prepare the parcel.", "Inspect the label.", "Log the batch number.")
        if lang == "en"
        else ("Подготовьте посылку.", "Проверьте ярлык.", "Запишите номер партии.")
    )
    answers = [{"question_id": "s1.q1", "evidence": evidence}] if evidence else []
    rows = [
        (
            question,
            {"role": "open_question", "questions_opened": [{"id": "s1.q1", "text": question}]},
        ),
        (filler[0], {"role": "instruction"}),
        (filler[1], {"role": "instruction"}),
        (filler[2], {"role": "instruction"}),
        (answer, {"role": "mechanism", "answers": answers}),
    ]
    result = evaluate(rows, overrides={"lang": lang})
    assert (not result.analysis.reader_outcomes[0]["open_questions"]) is closed
    assert [d.rule_id for d in result.diagnostics if d.rule_id == "QUD002"] == (
        [] if closed else ["QUD002"]
    )


@pytest.mark.parametrize(
    ("lang", "question", "command", "note"),
    [
        (
            "en",
            "Which command exports the audit ledger?",
            "ledgerctl export --format csv audit.db",
            "Save the exported table before archiving.",
        ),
        (
            "ru",
            "Какой командой выгрузить журнал проверок?",
            "ledgerctl export --format csv audit.db",
            "Сохраните таблицу перед архивацией.",
        ),
    ],
)
def test_grounded_command_answer_in_code_block_closes_question(lang, question, command, note):
    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.sources import make_source

    fillers = (
        ["Open the terminal.", "Check the working directory.", "Confirm disk space."]
        if lang == "en"
        else ["Откройте терминал.", "Проверьте каталог.", "Убедитесь в наличии места."]
    )
    text = "\n\n".join([question, *fillers, f"```sh\n{command}\n```", note]) + "\n"
    fixture = ReplayFixture.model_validate(
        {
            "extractions": [
                {
                    "text": question,
                    "extraction": {
                        "role": "open_question",
                        "questions_opened": [{"id": "s1.q1", "text": question}],
                    },
                },
                *[{"text": line, "extraction": {"role": "instruction"}} for line in fillers],
                {
                    "text": note,
                    "extraction": {
                        "role": "instruction",
                        "answers": [{"question_id": "s1.q1", "evidence": command}],
                    },
                },
            ]
        }
    )
    cfg = load_config(
        overrides={
            "lang": lang,
            "rules": {"QUD002": {"enabled": True}},
            "personas": [
                {
                    "id": "target",
                    "stereotype": "reader",
                    "load_ceiling": 4,
                    "informativeness_floor": 0,
                }
            ],
        }
    )
    result = lint(make_source("guide.md", text, "markdown"), cfg, ReplayExtractor(fixture))
    assert result.analysis.reader_outcomes[0]["open_questions"] == []
    assert [d for d in result.diagnostics if d.rule_id == "QUD002"] == []


@pytest.mark.parametrize(
    ("name", "lang", "expect_qud002", "text"),
    [
        (
            "en_answered_prose",
            "en",
            False,
            "How does the archive tool detect a truncated backup?\n\n"
            "Every archive begins with a short header.\n\n"
            "The header records the creation timestamp.\n\n"
            "It also stores the operator name.\n\n"
            "The tool compares the final byte count against the length stored in the header, "
            "and rejects the file if they differ.\n",
        ),
        (
            "en_unanswered_prose",
            "en",
            True,
            "How does the archive tool detect a truncated backup?\n\n"
            "Every archive begins with a short header.\n\n"
            "The header records the creation timestamp.\n\n"
            "It also stores the operator name.\n\n"
            "Backups are moved to cold storage every Sunday evening.\n",
        ),
        (
            "en_wrong_property",
            "en",
            True,
            "How long does the staging token remain valid?\n\n"
            "The service issues separate tokens for staging and production.\n\n"
            "Tokens are signed with an elliptic-curve key.\n\n"
            "Each token carries a unique identifier.\n\n"
            "A production token is encoded in base64 and weighs 180 bytes.\n",
        ),
        (
            "en_answered_command",
            "en",
            False,
            "Which command verifies the checksum of a downloaded bundle?\n\n"
            "Place the bundle in your release directory.\n\n"
            "Make sure the accompanying manifest sits beside it.\n\n"
            "Open a shell in that directory.\n\n"
            "```sh\nbundlectl verify --manifest release.sha256 release.tar.gz\n```\n\n"
            "Check that the command exits with status zero before deploying.\n",
        ),
        (
            "ru_answered_prose",
            "ru",
            False,
            "Как утилита архивации распознаёт обрезанную копию?\n\n"
            "Каждый архив начинается с короткого заголовка.\n\n"
            "В заголовке записано время создания.\n\n"
            "Там же хранится имя оператора.\n\n"
            "Утилита сравнивает итоговый размер файла с длиной из заголовка "
            "и отклоняет архив при расхождении.\n",
        ),
        (
            "ru_unanswered_prose",
            "ru",
            True,
            "Как утилита архивации распознаёт обрезанную копию?\n\n"
            "Каждый архив начинается с короткого заголовка.\n\n"
            "В заголовке записано время создания.\n\n"
            "Там же хранится имя оператора.\n\n"
            "По воскресеньям архивы переносят в холодное хранилище.\n",
        ),
        (
            "ru_wrong_property",
            "ru",
            True,
            "Сколько времени действует тестовый токен?\n\n"
            "Сервис выпускает отдельные токены для теста и продакшена.\n\n"
            "Токены подписываются ключом на эллиптической кривой.\n\n"
            "У каждого токена есть уникальный идентификатор.\n\n"
            "Боевой токен кодируется в base64 и занимает 180 байт.\n",
        ),
        (
            "ru_answered_command",
            "ru",
            False,
            "Какой командой проверить контрольную сумму скачанного пакета?\n\n"
            "Поместите пакет в каталог релиза.\n\n"
            "Убедитесь, что рядом лежит файл манифеста.\n\n"
            "Откройте терминал в этом каталоге.\n\n"
            "```sh\nbundlectl verify --manifest release.sha256 release.tar.gz\n```\n\n"
            "Перед выкладкой убедитесь, что команда завершилась с кодом ноль.\n",
        ),
    ],
)
def test_recorded_extract_v5_independent_controls_offline(name, lang, expect_qud002, text):
    from pathlib import Path

    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.sources import make_source

    fixture = ReplayFixture.load(
        Path(__file__).resolve().parent / "fixtures" / "question_closure_controls" / f"{name}.json"
    )
    cfg = load_config(
        overrides={
            "lang": lang,
            "rules": {"QUD002": {"enabled": True}},
            "personas": [
                {
                    "id": "target",
                    "stereotype": "software engineer",
                    "load_ceiling": 5,
                    "informativeness_floor": 0,
                }
            ],
        }
    )
    result = lint(make_source(f"{name}.md", text, "markdown"), cfg, ReplayExtractor(fixture))
    qud002 = [d for d in result.diagnostics if d.rule_id == "QUD002"]
    assert bool(qud002) is expect_qud002
