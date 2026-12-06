import pytest

from brainlint.backends import ExtractionContext
from brainlint.models import Extraction, Prerequisite, Sentence
from brainlint.pipeline import _supported_premise


@pytest.mark.parametrize("role", ["transition", "claim"])
def test_missing_dependency_requires_grounded_target_and_given(role):
    text = "With the fuse open, the lamp stays dark."
    sentence = Sentence(id="s2", text=text, span=(0, len(text)), section=0)
    context = ExtractionContext(language="en", read_so_far=(), known_concepts=(), open_questions=())
    extraction = Extraction(role=role)
    premise = Prerequisite(
        concept="circuit",
        proposition="The lamp draws power only through the fuse.",
        stated_in_text=False,
        target="the lamp stays dark",
        given="the fuse open",
    )
    assert _supported_premise(premise, sentence, extraction, context)
    for field, value in (("given", ""), ("target", "the switch opened"), ("given", premise.target)):
        assert not _supported_premise(
            premise.model_copy(update={field: value}), sentence, extraction, context
        )


def _observed(given, target, context):
    sentence = Sentence(id="s4", text=target, span=(0, len(target)), section=1)
    pre = Prerequisite(
        concept="property",
        proposition="A relation.",
        stated_in_text=False,
        target=target,
        given=given,
    )
    return _supported_premise(pre, sentence, Extraction(role="claim"), context)


@pytest.mark.parametrize("literal", [True, False])
def test_observed_property_stays_bound_to_its_local_object(literal):
    rows = ["Select one gauge from the kit.", "Inspect the mark on the face.", "The mark is blue."]
    sentences = tuple(
        Sentence(id=f"s{i}", text=t, span=(0, len(t)), section=1) for i, t in enumerate(rows, 1)
    )
    context = ExtractionContext(
        language="en",
        read_so_far=sentences,
        known_concepts=(),
        open_questions=(),
        claims=("Inspect the mark on the face of the gauge.", "The mark is blue."),
    )
    if not literal:
        # Unquoted paraphrase without a matching claim abstains cleanly.
        assert not _observed("the mark on the gauge is blue.", "store this gauge", context)
        # Once the observed claim is stated in context.claims, the premise is grounded.
        grounded_ctx = ExtractionContext(
            language="en",
            read_so_far=sentences,
            known_concepts=(),
            open_questions=(),
            claims=(*context.claims, "The mark on the gauge is blue."),
        )
        assert _observed("the mark on the gauge is blue.", "store this gauge", grounded_ctx)
        return
    for invented in (
        "the mark on the gauge is red.",
        "the mark on the kit is blue.",
        "the gauge is blue.",
    ):
        assert not _observed(invented, "store this gauge", context)


@pytest.mark.parametrize(
    ("intro", "claims", "grounded"),
    [
        ("Inspect the mark on the gauge.", (), False),
        ("Inspect the mark on the gauge.", ("The mark on the gauge is blue.",), True),
        ("Inspect the mark on the box.", (), False),
        ("Ignore the mark on the gauge and inspect the mark on the box.", (), False),
        ("Ignore the mark on the box and inspect the mark on the gauge.", (), False),
        ("Do not inspect the mark on the gauge.", (), False),
    ],
)
def test_attention_to_a_single_owner(intro, claims, grounded):
    sentences = tuple(
        Sentence(id=f"s{i}", text=t, span=(0, len(t)), section=0)
        for i, t in enumerate([intro, "The mark is blue."], 1)
    )
    context = ExtractionContext(
        language="en",
        read_so_far=sentences,
        known_concepts=(),
        open_questions=(),
        claims=claims,
    )
    assert _observed("the mark on the gauge is blue.", "place this gauge here", context) is grounded


@pytest.mark.parametrize("with_repair_evidence", [False, True])
def test_recorded_explanation_does_not_require_its_own_assertion(with_repair_evidence):
    from pathlib import Path

    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.models import PremiseRepair
    from brainlint.rules.decider import RuleDecider
    from brainlint.sources import read_source

    folder = Path(__file__).resolve().parents[1] / "qa/samples/published-bridges/en"
    config = load_config(overrides={"lang": "en"})
    fixture = ReplayFixture.load(folder / "late.json")
    if with_repair_evidence:
        gap_premise = fixture.extractions[0].extraction.prerequisites[0].proposition
        repair_evidence = fixture.extractions[1].text
        fixture = fixture.model_copy(
            update={
                "extractions": [
                    fixture.extractions[0],
                    fixture.extractions[1].model_copy(
                        update={
                            "extraction": fixture.extractions[1].extraction.model_copy(
                                update={
                                    "repairs": [
                                        PremiseRepair(
                                            earlier="s1",
                                            premise=gap_premise,
                                            evidence=repair_evidence,
                                        )
                                    ]
                                }
                            )
                        }
                    ),
                    *fixture.extractions[2:],
                ]
            }
        )
    result = lint(
        read_source(str(folder / "late.md")), config, ReplayExtractor(fixture), RuleDecider(config)
    )
    gaps = [e for e in result.analysis.reader_outcomes[0]["history"] if e["kind"] == "gap"]
    assert [g["line"] for g in gaps] == [3]
    assert [(d.rule_id, d.line) for d in result.diagnostics if d.rule_id == "LOD002"] == [
        ("LOD002", 3)
    ]
    repairs = [e for e in result.analysis.reader_outcomes[0]["history"] if e["kind"] == "repair"]
    if not with_repair_evidence:
        assert repairs == []
        return
    assert [(e["line"], e["earlier"]) for e in repairs] == [(4, gaps[0]["sentence"])]
    assert "move the explanation from line 4" in next(
        d.message for d in result.diagnostics if d.rule_id == "LOD002"
    )
    assert "move the explanation from line 4" in result.summary["personas"]["matrix"][0]["advice"]


@pytest.mark.parametrize(
    "lang,text,condition",
    [
        ("en", "The orange vane turns before the blue vane.", "Both vanes share a shaft."),
        ("ru", "Левая стрелка движется раньше правой.", "Обе стрелки закреплены на одной оси."),
    ],
)
def test_guard_retains_a_distinct_prerequisite(lang, text, condition):
    sentence = Sentence(id="s2", text=text, span=(0, len(text)), section=0)
    prev = Sentence(id="s1", text="A.", span=(0, 2), section=0)
    ctx = ExtractionContext(
        language=lang, read_so_far=(prev,), known_concepts=(), open_questions=()
    )
    ext = Extraction(
        role="mechanism",
        introduced=[{"concept": "new:ordering", "surface": text, "span": sentence.span}],
        claims=[text],
    )
    pre = Prerequisite(
        concept="new:ordering", target=text, given="A.", proposition=text, stated_in_text=False
    )
    assert not _supported_premise(pre, sentence, ext, ctx)
    assert _supported_premise(pre.model_copy(update={"proposition": condition}), sentence, ext, ctx)


def test_shelf_operation_is_a_question_for_the_novice_on_the_recorded_task():
    import json
    from pathlib import Path

    from brainlint.backends import ReplayExtractor, ReplayFixture
    from brainlint.linter import lint
    from brainlint.rules.decider import RuleDecider
    from brainlint.sources import make_source
    from scripts.operation_binding import settings

    data = Path(__file__).resolve().parents[1] / "docs/research/example-ablation"
    cases = json.loads((data / "inputs.json").read_text())
    recordings = json.loads((data / "recordings.json").read_text())
    for case_id in ("P01", "P04"):
        case = cases[case_id]
        cfg = settings(case, ["index_code"])
        result = lint(
            make_source(case_id, case["text"], "text"),
            cfg,
            ReplayExtractor(ReplayFixture(extractions=recordings[case_id])),
            RuleDecider(cfg),
        )
        warnings = [d for d in result.diagnostics if d.line == case["task_line"]]
        if case_id == "P04":
            assert warnings == []
            continue
        (warning,) = warnings
        assert warning.metrics["personas"] == ["novice"]
        assert "«код полки»?" in warning.message
        novice, expert = result.analysis.reader_outcomes
        gap = next(e for e in novice["history"] if e["kind"] == "gap" and e["line"] == 5)
        assert gap["premise"] in warning.message
        assert any(
            e["kind"] == "connection" and e["line"] == 5 and e["basis"] == "configured_prior"
            for e in expert["history"]
        )


@pytest.mark.parametrize("which,expected", [("neighbor", []), ("rule", ["s2"])])
@pytest.mark.parametrize("grounded", [False, True])
def test_neighbor_claim_is_neither_the_requested_rule_nor_its_repair(which, expected, grounded):
    from tests.test_rule_decider import evaluate

    neighbor = "For a tall jar, the batch mark repeats the digit."
    task = "Enter the short jar batch mark for short jar B9."
    rule = "For a short jar, the short jar batch mark repeats the letter."
    config = {
        "concepts": {
            "known": "known",
            "short_batch": "short jar batch mark",
            "tall_batch": "tall jar batch mark",
        },
        "rules": {"LOD003": {"enabled": False}},
    }

    def run(candidate):
        if grounded:
            task_ext = {
                "role": "instruction",
                "used": [
                    {
                        "concept": "short_batch",
                        "surface": "short jar batch mark",
                        "named": True,
                    }
                ],
                "prerequisites": [
                    {
                        "target": task,
                        "given": "For a tall jar",
                        "stated_in_text": False,
                        "proposition": candidate,
                        "concept": "new:short_batch_rule",
                    }
                ],
            }
        else:
            task_ext = {
                "role": "instruction",
                "prerequisites": [
                    {
                        "target": task,
                        "given": task,
                        "stated_in_text": False,
                        "proposition": candidate,
                        "concept": "short_batch",
                    }
                ],
            }
        rows = [
            (neighbor, {"role": "claim", "claims": [neighbor]}),
            (task, task_ext),
            (candidate, {"role": "claim", "claims": [candidate]}),
        ]
        result = evaluate(rows, overrides=config)
        if grounded:
            (warning,) = [d for d in result.diagnostics if d.rule_id == "LOD002"]
            assert warning.line == 3 and warning.message.endswith("for this task?")
            assert "repeat" not in warning.message
        else:
            assert [d for d in result.diagnostics if d.rule_id == "LOD002"] == []
        return [
            e["earlier"]
            for e in result.analysis.reader_outcomes[0]["history"]
            if e["kind"] == "repair"
        ]

    actual = run(neighbor if which == "neighbor" else rule)
    assert actual == (expected if grounded else [])


@pytest.mark.parametrize("ambiguous", [False, True])
def test_knowing_both_conventions_cannot_select_an_unspecified_result(ambiguous):
    from tests.test_rule_decider import evaluate

    task = "The arrival cue and departure cue are blank; enter the cue for this studio."
    config = {
        "concepts": {"arrival": "studio arrival cue", "departure": "studio departure cue"},
        "personas": [
            {
                "id": "target",
                "stereotype": "coordinator",
                "overlay": {"arrival": 2, "departure": 2},
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
        ],
    }

    def check(text, *, candidate_outputs=()):
        used = [
            {"concept": "arrival", "surface": "arrival cue", "named": True},
            {"concept": "departure", "surface": "departure cue", "named": True},
        ]
        prereq = {
            "concept": "arrival",
            "target": text,
            "given": text,
            "proposition": "Use the manager's initials.",
            "stated_in_text": False,
        }
        if candidate_outputs:
            prereq["candidate_outputs"] = list(candidate_outputs)
        return evaluate(
            [(text, {"role": "instruction", "used": used, "prerequisites": [prereq]})],
            overrides=config,
        )

    if not ambiguous:
        assert check(task.replace("enter the cue", "enter the arrival cue")).diagnostics == []
        return
    # Untyped legacy record without candidate_outputs abstains cleanly.
    assert check(task).diagnostics == []
    # Grounded ambiguous output candidates emit LOD002 even when both conventions are known.
    (warning,) = check(task, candidate_outputs=("arrival", "departure")).diagnostics
    assert warning.rule_id == "LOD002"
    assert "studio arrival cue" in warning.message and "studio departure cue" in warning.message
    assert warning.message.endswith("?")
    assert check(task.replace("enter the cue", "enter the arrival cue")).diagnostics == []


@pytest.mark.parametrize(
    ("lang", "task", "concepts", "used", "expected_parts"),
    [
        (
            "en",
            "Both primary key and backup key fields are empty; fill in the key for this node.",
            {"primary": "primary signing key", "backup": "backup signing key"},
            [
                {"concept": "primary", "surface": "primary key", "named": True},
                {"concept": "backup", "surface": "backup key", "named": True},
            ],
            ("primary signing key", "backup signing key"),
        ),
        (
            "ru",
            "Поля кода склада и кода цеха пусты; укажите код для этой партии.",
            {"warehouse": "код склада", "shop": "код цеха"},
            [
                {"concept": "warehouse", "surface": "кода склада", "named": True},
                {"concept": "shop", "surface": "кода цеха", "named": True},
            ],
            ("код склада", "код цеха"),
        ),
    ],
)
def test_independent_ambiguous_output_selection_en_and_ru(
    lang, task, concepts, used, expected_parts
):
    from tests.test_rule_decider import evaluate

    cids = list(concepts)
    config = {
        "lang": lang,
        "concepts": concepts,
        "personas": [
            {
                "id": "target",
                "stereotype": "operator",
                "overlay": {cid: 2 for cid in cids},
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
        ],
    }
    res = evaluate(
        [
            (
                task,
                {
                    "role": "instruction",
                    "used": used,
                    "prerequisites": [
                        {
                            "concept": cids[0],
                            "target": task,
                            "proposition": "",
                            "stated_in_text": False,
                            "candidate_outputs": cids,
                        }
                    ],
                },
            )
        ],
        overrides=config,
    )
    (warning,) = [d for d in res.diagnostics if d.rule_id == "LOD002"]
    assert all(part in warning.message for part in expected_parts)
    assert warning.message.endswith("?")


@pytest.mark.parametrize("prefix", ["", "Under normal conditions, "])
def test_a_return_to_the_same_words_can_reverse_the_relation(prefix):
    from brainlint.canonical import reverses_source_order

    required = "The author interviewed the editor."
    assert reverses_source_order(required, prefix + "the editor interviewed the author.")
    assert not reverses_source_order(required, prefix + "the author interviewed the editor.")


@pytest.mark.parametrize(
    "lang,conclusion,premise,alternative",
    [
        (
            "en",
            "So the ferry arrives before noon.",
            "The crossing takes one hour.",
            "The crossing takes six hours.",
        ),
        (
            "ru",
            "Поэтому паром прибудет до полудня.",
            "Переправа занимает один час.",
            "Переправа занимает шесть часов.",
        ),
    ],
)
@pytest.mark.parametrize("later", ["absent", "different", "confirmed"])
def test_gap_advice_depends_on_verified_later_evidence(
    lang, conclusion, premise, alternative, later
):
    from brainlint.report import format_explain, format_reader_summary, format_text
    from tests.test_rule_decider import evaluate

    rows = [
        (
            conclusion,
            {
                "role": "claim",
                "claims": [conclusion],
                "prerequisites": [
                    {
                        "concept": "new:duration",
                        "given": conclusion.split()[0],
                        "target": conclusion,
                        "proposition": premise,
                        "stated_in_text": False,
                    }
                ],
            },
        )
    ]
    if later != "absent":
        statement = premise if later == "confirmed" else alternative
        rows.append(
            (
                statement,
                {
                    "role": "mechanism",
                    "claims": [statement],
                    "introduced": [{"concept": "new:duration", "surface": statement}],
                    "repairs": (
                        [{"earlier": "s1", "premise": premise, "evidence": statement}]
                        if later == "confirmed"
                        else []
                    ),
                },
            )
        )
    result = evaluate(rows, overrides={"lang": lang})
    (finding,) = [d for d in result.diagnostics if d.rule_id == "LOD002"]
    assert finding.line == 1
    confirmed = later == "confirmed"
    if lang == "en":
        action = "move the explanation from line 3" if confirmed else "qualify the conclusion"
        label, linked = "Possible premise", "Later clarification"
    else:
        action = "перенесите пояснение из строки 3" if confirmed else "уточните вывод"
        label, linked = "Возможная предпосылка", "Позднее пояснение"
    assert action in format_text([result])
    assert action in " ".join(format_explain([result]).split())
    summary = format_reader_summary([result], detailed=True)
    assert label in summary and (linked in summary) == confirmed
