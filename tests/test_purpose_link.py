import json
from pathlib import Path

import pytest

from brainlint import cli
from tests.test_rule_decider import evaluate


def test_recorded_readme_purpose_before_mechanism(tmp_path, capsys):
    fixture = Path(__file__).parent / "fixtures/readme-purpose.json"
    data = json.loads(fixture.read_text())
    article = tmp_path / "intro.md"
    article.write_text("# brainlint\n\n" + " ".join(row["text"] for row in data["extractions"]))
    assert (
        cli.main(
            [
                "check",
                str(article),
                "--backend",
                "replay",
                "--fixtures",
                str(fixture),
                "--format",
                "json",
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert len(result["texts"]) == 1
    assert result["diagnostics"] == []


@pytest.mark.parametrize(
    "lang,actor,object_,pronoun,purpose,mechanism,other_task,fact",
    [
        (
            "en",
            "The scanner",
            "cracks",
            "It",
            "The scanner lets inspectors spot cracks.",
            "It measures cracks using ultrasound.",
            "The scanner helps count packages.",
            "The scanner sits near the cracks.",
        ),
        (
            "ru",
            "Датчик",
            "трещины",
            "Он",
            "Датчик позволяет найти трещины.",
            "Он измеряет трещины ультразвуком.",
            "Датчик помогает считать коробки.",
            "Датчик лежит возле трещины.",
        ),
    ],
)
def test_purpose_requires_both_subject_and_task(
    lang, actor, object_, pronoun, purpose, mechanism, other_task, fact
):
    def ref(cid, surface):
        return {"concept": "new:" + cid, "surface": surface}

    step = (
        mechanism,
        {
            "role": "mechanism",
            "introduced": [ref("method", mechanism.split()[-1][:-1])],
            "used": [ref("scanner", pronoun), ref("crack", object_)],
        },
    )

    def warns(prefix):
        result = evaluate([*prefix, step], overrides={"lang": lang})
        return any(
            s.rule_id == "QUD001" for s in result.analysis.steps[-1].personas[0].decision.candidates
        )

    def prior(text, subject="scanner", name=actor):
        refs = [ref(subject, name)]
        if object_ in text:
            refs.append(ref("crack", object_))
        return [(text, {"role": "claim", "used": refs, "claims": [text]})]

    assert not warns(prior(purpose))
    assert warns([])
    assert warns(prior(other_task))
    assert warns(prior(fact))
    alternate = "The camera" if lang == "en" else "Камера"
    assert warns(prior(purpose.replace(actor, alternate), "camera", alternate))
