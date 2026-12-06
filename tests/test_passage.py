import json

import pytest

from brainlint import cli


@pytest.mark.parametrize(
    ("lang", "task", "aside", "resume", "later"),
    [
        (
            "en",
            "Read the pressure gauge.",
            "For calibration, adjust the silver dial.",
            "Record the gauge reading.",
            "The silver dial sets the baseline.",
        ),
        (
            "ru",
            "Снимите показание датчика.",
            "Для ремонта, осмотрите пружину.",
            "Запишите показание датчика.",
            "Пружина задаёт исходное положение.",
        ),
    ],
)
def test_retrospective_evidence_uses_later_detail(
    tmp_path, capsys, lang, task, aside, resume, later
):
    article = tmp_path / "guide.txt"
    article.write_text("\n\n".join([task, aside, resume, later]))
    fixture = tmp_path / "guide.json"
    fixture.write_text(
        json.dumps(
            {
                "extractions": [
                    {"text": text, "extraction": {"role": role}}
                    for text, role in [
                        (task, "instruction"),
                        (aside, "claim"),
                        (resume, "instruction"),
                        (later, "claim"),
                    ]
                ],
                "signals": [{"text": aside, "persona_id": "target", "rule_id": "RED002"}],
            }
        )
    )
    args = [
        "check",
        str(article),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--lang",
        lang,
    ]
    cli.main([*args, "--format", "json"])
    original = json.loads(capsys.readouterr().out)["texts"][0]["summary"]
    cli.main([*args, "--passage-review", "--format", "json"])
    expanded = json.loads(capsys.readouterr().out)["texts"][0]["summary"]
    (item,) = expanded.pop("passage_review")
    assert expanded.pop("passage_review_status") == "supplied_signals"
    assert expanded == original
    assert item["action"] == "keep"
    assert [item[k]["line"] for k in ("before", "thought", "return", "later_use")] == [1, 3, 5, 7]
    assert item["thought"]["text"] == aside
    cli.main([*args, "--passage-review"])
    rendered = capsys.readouterr().out
    assert ("Дальнейшее применение" if lang == "ru" else "Later use") in rendered


def test_disabled_status_is_actionable(examples, capsys):
    base = examples / "en"
    args = [
        "check",
        str(base / "event-loop.md"),
        "--backend",
        "replay",
        "--fixtures",
        str(base / "fixtures/event-loop.json"),
        "--passage-review",
    ]
    cli.main(args)
    assert "--config FILE" in capsys.readouterr().out
    cli.main([*args, "--format", "json"])
    assert (
        json.loads(capsys.readouterr().out)["texts"][0]["summary"]["passage_review_status"]
        == "disabled"
    )


def test_single_new_marker_in_return_instruction(tmp_path, capsys):
    rows = [
        "Lift one print by its edges.",
        "A crescent marks the open edge of the sleeve.",
        "Slide the print in at the crescent.",
    ]
    path = tmp_path / "filing.txt"
    path.write_text("\n\n".join(rows))
    fixture = tmp_path / "signals.json"
    fixture.write_text(
        json.dumps(
            {
                "extractions": [
                    {"text": text, "extraction": {"role": role}}
                    for text, role in zip(
                        rows, ("instruction", "claim", "instruction"), strict=True
                    )
                ],
                "signals": [{"text": rows[1], "persona_id": "target", "rule_id": "RED002"}],
            }
        )
    )
    cli.main(
        [
            "check",
            str(path),
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--passage-review",
            "--format",
            "json",
        ]
    )
    (item,) = json.loads(capsys.readouterr().out)["texts"][0]["summary"]["passage_review"]
    assert item["action"] == "keep" and item["later_use"]["text"] == rows[2]


@pytest.mark.parametrize(
    "lang,task,resume,permission,history,ordinary",
    [
        (
            "en",
            "Inspect the print batch.",
            "Release the batch at the loading dock.",
            "A countersignature permits the press operator to proceed.",
            "The print shop formerly displayed its retired logo on visitor stationery.",
            "The reception desk stocks blue envelopes.",
        ),
        (
            "ru",
            "Сверьте остаток на складе.",
            "Внесите остаток в ведомость.",
            "Второй свидетель придаёт исправлению законную силу.",
            "Прежний заведующий коллекционировал сувенирные марки.",
            "На стене конторы висит календарь.",
        ),
    ],
)
@pytest.mark.parametrize("kind", ["permission", "ordinary", "history_untyped", "history_aside"])
def test_permission_and_disposable_background(
    tmp_path, capsys, lang, task, resume, permission, history, ordinary, kind
):
    path = tmp_path / "guide.txt"
    fixture = tmp_path / "signals.json"
    claim, aside, expected = {
        "permission": (permission, False, []),
        "ordinary": (ordinary, False, []),
        "history_untyped": (history, False, []),
        "history_aside": (history, True, ["cut"]),
    }[kind]
    rows = [task, claim, resume]
    path.write_text("\n\n".join(rows))
    extractions = [
        {"text": rows[0], "extraction": {"role": "instruction"}},
        {
            "text": rows[1],
            "extraction": {"role": "claim", **({"disposable_aside": True} if aside else {})},
        },
        {"text": rows[2], "extraction": {"role": "instruction"}},
    ]
    fixture.write_text(
        json.dumps(
            {
                "extractions": extractions,
                "signals": [{"text": claim, "persona_id": "target", "rule_id": "RED002"}],
            }
        )
    )
    assert cli.main(
        [
            "check",
            str(path),
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--lang",
            lang,
            "--passage-review",
            "--format",
            "json",
        ]
    ) in (0, 1)
    items = json.loads(capsys.readouterr().out)["texts"][0]["summary"]["passage_review"]
    assert [item["action"] for item in items] == expected


@pytest.mark.parametrize(
    ("lang", "task", "aside_text", "resume", "expected"),
    [
        (
            "en",
            "Calibrate the pressure sensor.",
            "The workshop once painted its outer cabinets pale green.",
            "Record the sensor baseline in the log.",
            ["cut"],
        ),
        (
            "en",
            "Calibrate the pressure sensor.",
            "The workshop once painted its pressure sensor casing green.",
            "Record the sensor baseline in the log.",
            ["keep"],
        ),
        (
            "ru",
            "Проверьте датчик давления.",
            "В старом здании на втором этаже находилась столовая.",
            "Запишите показания датчика в журнал.",
            ["cut"],
        ),
    ],
)
def test_independent_disposable_aside_still_respects_task_terms(
    tmp_path, capsys, lang, task, aside_text, resume, expected
):
    path = tmp_path / "manual.txt"
    fixture = tmp_path / "signals.json"
    rows = [task, aside_text, resume]
    path.write_text("\n\n".join(rows))
    fixture.write_text(
        json.dumps(
            {
                "extractions": [
                    {"text": task, "extraction": {"role": "instruction"}},
                    {"text": aside_text, "extraction": {"role": "claim", "disposable_aside": True}},
                    {"text": resume, "extraction": {"role": "instruction"}},
                ],
                "signals": [{"text": aside_text, "persona_id": "target", "rule_id": "RED002"}],
            }
        )
    )
    assert cli.main(
        [
            "check",
            str(path),
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--lang",
            lang,
            "--passage-review",
            "--format",
            "json",
        ]
    ) in (0, 1)
    items = json.loads(capsys.readouterr().out)["texts"][0]["summary"]["passage_review"]
    assert [item["action"] for item in items] == expected


@pytest.mark.parametrize(
    "resume", ["Внесите акт замены в журнал пломбы.", "Внесите его номер в журнал пломбы."]
)
def test_permission_in_rst_followed_by_its_example(tmp_path, capsys, resume):
    claim = "Подпись начальника разрешает изменить запись."
    example = "Например, начальник подписывает акт при повреждении оттиска."
    start = "Запишите номер пломбы в журнал."
    note = "При повреждении пломбы получите у начальника смены акт замены."
    path = tmp_path / "guide.rst"
    path.write_text(
        f"{start}\n\n.. note::\n    {note}\n\nОформление замены\n=================\n\n"
        f"{claim}\n\n{example}\n\n{resume}"
    )
    rows = [start, note, claim, example, resume]
    fixture = tmp_path / "responses.json"
    fixture.write_text(
        json.dumps(
            {
                "extractions": [
                    {
                        "text": text,
                        "extraction": {
                            "role": role,
                            "used": [{"concept": "new:replacement", "surface": "акт замены"}]
                            if "акт замены" in text and "акт замены" in resume
                            else [],
                        },
                    }
                    for text, role in zip(
                        rows,
                        ["instruction", "instruction", "claim", "example", "instruction"],
                        strict=True,
                    )
                ],
                "signals": [
                    {"text": text, "persona_id": "target", "rule_id": "RED002"}
                    for text in (claim, example)
                ],
            }
        )
    )
    assert cli.main(
        [
            "check",
            str(path),
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--lang",
            "ru",
            "--passage-review",
            "--format",
            "json",
        ]
    ) in (0, 1)
    summary = json.loads(capsys.readouterr().out)["texts"][0]["summary"]
    assert summary["passage_review_status"] == "supplied_signals"
    assert [(i["thought"]["line"], i["action"]) for i in summary["passage_review"]] == [
        (11, "keep")
    ]


@pytest.mark.parametrize(
    "lang,first,head,value,key,aside,last",
    [
        (
            "en",
            "File the samples.",
            "Label",
            "Shelf",
            "Coral",
            "The lobby once had a fountain.",
            "Return the samples.",
        ),
        (
            "ru",
            "Разложите образцы.",
            "Метка",
            "Полка",
            "Янтарь",
            "В фойе раньше стоял фонтан.",
            "Верните образцы.",
        ),
    ],
)
def test_table_key_and_removable_prose(
    tmp_path, capsys, lang, first, head, value, key, aside, last
):
    article = tmp_path / "catalog.md"
    article.write_text(
        f"{first}\n\n| {head} | {value} |\n| --- | --- |\n| {key} | 7 |\n\n{aside}\n\n{last}\n"
    )
    roles = [
        (first, "instruction"),
        (head, "claim"),
        (value, "claim"),
        (key, "filler"),
        ("7", "claim"),
        (aside, "filler"),
        (last, "instruction"),
    ]
    fixture = tmp_path / "catalog.json"
    fixture.write_text(
        json.dumps(
            {
                "extractions": [{"text": t, "extraction": {"role": r}} for t, r in roles],
                "signals": [
                    {"text": t, "persona_id": "target", "rule_id": "RED002"} for t in (key, aside)
                ],
            }
        )
    )
    args = [
        "check",
        str(article),
        "--lang",
        lang,
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--format",
        "json",
    ]
    cli.main(args)
    ordinary = json.loads(capsys.readouterr().out)
    cli.main([*args, "--passage-review"])
    reviewed = json.loads(capsys.readouterr().out)
    summary = reviewed["texts"][0]["summary"]
    assert summary.pop("passage_review_status") == "supplied_signals"
    assert [
        (i["thought"]["line"], i["thought"]["text"], i["action"])
        for i in summary.pop("passage_review")
    ] == [(5, key, "keep"), (7, aside, "cut")]
    assert reviewed == ordinary
