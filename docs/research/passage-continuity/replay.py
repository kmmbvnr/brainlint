"""Offline study of instruction selection around an RST note. Run from the checkout."""

import json
import re
from pathlib import Path

from brainlint.backends import ReplayDecider, ReplayExtractor, ReplayFixture, build_backends
from brainlint.config import load_config
from brainlint.diagnostics import LineIndex
from brainlint.linter import lint
from brainlint.models import Role
from brainlint.passage import _terms, passage_review
from brainlint.sources import make_source, read_source
from scripts.publication_transfer import CASES, DATA

HERE = Path(__file__).parent
# Only a top-level RST note with indented body. The study makes no inference
# about unmarked prose, other directive kinds, or nested directives.
NOTE = re.compile(r"^\.\. note::[^\n]*\n(?:[ \t]+[^\n]*\n|\n)+", re.M)


def selected(step, reader):
    p = next(p for p in step.personas if p.persona_id == reader)
    return any(s.rule_id == "RED002" for s in (*p.decision.candidates, *p.decision.signals))


def compare(result):
    text = result.source_text
    steps = result.analysis.steps
    index = LineIndex(text)
    proposals = []

    def lines(first, last):
        return [
            index.position(first.sentence.span[0])[0],
            index.position(last.sentence.span[1] - 1)[0],
        ]

    for note in NOTE.finditer(text):
        before = [
            s
            for s in steps
            if s.sentence.span[0] < note.start() and s.extraction.role == Role.INSTRUCTION
        ]
        embedded = [
            s
            for s in steps
            if note.start() <= s.sentence.span[0] < note.end()
            and s.extraction.role == Role.INSTRUCTION
        ]
        later = [s for s in steps if s.sentence.span[0] >= note.end()]
        if (
            not before
            or len(embedded) != 1
            or not later
            or later[0].sentence.section == embedded[0].sentence.section
        ):
            continue
        resume = next(
            (i for i, s in enumerate(later) if s.extraction.role == Role.INSTRUCTION), None
        )
        if resume is None or not 2 <= resume <= 6:
            continue
        intro, following = later[:resume], later[resume]
        if any(s.sentence.section != following.sentence.section for s in intro):
            continue
        overlap = _terms(before[-1]) & _terms(following)
        if not overlap:
            continue
        for reader in result.analysis.personas.ids:
            flags = [s for s in intro if selected(s, reader)]
            examples = [s for s in flags if s.extraction.role == Role.EXAMPLE]
            if len(flags) < 2 or not examples:
                continue
            shared = set(embedded[0].extraction.concept_ids()) & set(
                following.extraction.concept_ids()
            )
            carried = (_terms(embedded[0]) - _terms(before[-1])) & _terms(following)
            proposals.append(
                dict(
                    reader=reader,
                    before=lines(before[-1], before[-1]),
                    note=lines(embedded[0], embedded[0]),
                    passage=lines(intro[0], intro[-1]),
                    next=lines(following, following),
                    flags=[s.sentence.id for s in flags],
                    span=[intro[0].sentence.span[0], intro[-1].sentence.span[1]],
                    claim_lines=[lines(s, s)[0] for s in flags if s.extraction.role == Role.CLAIM],
                    shared=sorted(overlap),
                    note_dependency=sorted(shared | carried),
                    retain=[
                        s.sentence.id
                        for s in intro
                        if s.extraction.role in (Role.MECHANISM, Role.EXAMPLE)
                    ],
                    example=examples[0].sentence.text,
                )
            )
    return proposals


def control(case):
    rows = [case[k] for k in ("before", "note", "claim", "example", "next")]
    heading = case["heading"]
    text = (
        f"{rows[0]}\n\n.. note::\n    {rows[1]}\n\n{heading}\n{'=' * len(heading)}\n\n"
        + "\n\n".join(rows[2:])
    )
    source = make_source(case["lang"], text, "rst")
    extractions = []
    for i, (line, role) in enumerate(
        zip(rows, ["instruction", "instruction", "claim", "example", "instruction"], strict=True)
    ):
        refs = (
            [{"concept": "new:replacement", "surface": case["token"]}]
            if i in (1, 4) and case["token"]
            else []
        )
        extractions.append(dict(text=line, extraction=dict(role=role, used=refs)))
    fx = ReplayFixture.model_validate(
        dict(
            extractions=extractions,
            signals=[dict(text=rows[i], persona_id="target", rule_id="RED002") for i in (2, 3)],
        )
    )
    cfg = load_config(
        overrides={
            "lang": case["lang"],
            "personas": [
                dict(
                    id="target",
                    stereotype="novice",
                    goal=case["goal"],
                    load_ceiling=3,
                    informativeness_floor=0,
                )
            ],
        }
    )
    return lint(source, cfg, ReplayExtractor(fx), ReplayDecider(fx))


def report(name, result):
    print(
        name,
        "baseline",
        [(i["reader"], i["action"], i["thought"]["line"]) for i in passage_review(result)],
    )
    for p in compare(result):
        print(json.dumps(p, ensure_ascii=False))
        if p["note_dependency"]:
            print("Abstain: the next instruction depends on the note.")
        else:
            start, end = p["passage"]
            claims = ", ".join(map(str, p["claim_lines"]))
            if result.summary["lang"] == "ru":
                print(
                    f"{p['reader']}: Сократите вводные утверждения (стр. {claims}) "
                    f"перед инструкцией на стр. {p['next'][0]}. Сохраните пояснения "
                    f"и пример из строк {start}–{end}: {p['example']}"
                )
            else:
                print(
                    f"{p['reader']}: Shorten the introductory claims on lines {claims} "
                    f"before the instruction on line {p['next'][0]}. Preserve the explanation "
                    f"and the worked example from lines {start}–{end}: {p['example']}"
                )


if __name__ == "__main__":
    for name in CASES:
        path = DATA / "texts" / name
        cfg = load_config(
            str(DATA / (name.split("-")[0] + ".yaml")),
            overrides={
                "llm": {
                    "backend": "replay",
                    "fixtures": str(DATA / "records" / (path.stem + ".json")),
                }
            },
        )
        report(name, lint(read_source(str(path)), cfg, *build_backends(cfg)))
    for case in json.loads((HERE / "controls.json").read_text()):
        report(case["lang"], control(case))

        # Additional stress test: the required replacement is referred to indirectly
        # and the extractor supplies no cross-sentence reference for it.
        next_step = {
            "en": "File its serial number in the label record.",
            "ru": "Внесите его номер в журнал пломбы.",
        }
        report(
            case["lang"] + "-implicit",
            control(case | {"next": next_step[case["lang"]], "token": ""}),
        )

    frozen = json.loads(Path("qa/samples/passage-edits/cases.json").read_text())["cases"]
    for name, case in frozen.items():
        cfg = load_config(overrides=case["config"])
        fixture = ReplayFixture.model_validate(case["fixture"])
        source = make_source(name, case["text"], "markdown")
        report(name, lint(source, cfg, ReplayExtractor(fixture), ReplayDecider(fixture)))
        if name == "en-route":
            rows = fixture.extractions
            rows[1].text = "A crescent marks the open edge of the sleeve."
            rows[2].text = "Slide the print in at the crescent."
            for signal in fixture.signals:
                signal.text = rows[1].text
            text = "# Filing a print\n\n" + "\n\n".join(r.text for r in rows)
            report(
                "crescent",
                lint(
                    make_source("crescent", text, "markdown"),
                    cfg,
                    ReplayExtractor(fixture),
                    ReplayDecider(fixture),
                ),
            )
