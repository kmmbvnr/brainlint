"""Paired, offline B/C runs using the ordinary CLI and fixed shared extractions."""

import json

import pytest
import yaml

from brainlint import cli


@pytest.mark.parametrize(
    "language,term,profile,goal,premise,current,suffix",
    [
        (
            "en",
            "scale",
            "I teach scale drawing.",
            "Read a plan.",
            "Lengths change by the same factor.",
            "Use the scale to find the width.",
            "The scale has a different convention here.",
        ),
        (
            "ru",
            "масштаб",
            "Я преподаю масштабное черчение.",
            "Прочитать план.",
            "Длины изменяются в одинаковое число раз.",
            "Примените масштаб для определения ширины.",
            "Здесь масштаб определяется по другому соглашению.",
        ),
    ],
)
def test_profile_comparison(
    tmp_path, capsys, language, term, profile, goal, premise, current, suffix
):
    reader = dict(stereotype=profile, goal=goal, load_ceiling=3, informativeness_floor=0)
    personas = [
        dict(reader, id="free", audience="primary"),
        dict(reader, id="explicit", overlay={"ratio": 0}),
        dict(reader, id="other", stereotype="Different reader"),
    ]
    config = tmp_path / "readers.yaml"
    config.write_text(yaml.safe_dump(dict(concepts={"ratio": term}, personas=personas)))
    path = tmp_path / "source.txt"
    fixture = tmp_path / "steps.json"
    observation = {
        "role": "claim",
        "used": [{"concept": "ratio", "surface": term}],
        "prerequisites": [{"concept": "ratio", "proposition": premise, "stated_in_text": False}],
    }
    base = dict(language=language, stereotype=profile, goal=goal, misconceptions=[])
    term_record = dict(base, kind="term", item=term, status="known", quote=profile)
    prop_record = dict(
        base, kind="proposition", item=premise, status="supported", scope="general", quote=profile
    )

    def run(arm, entries, extra=""):
        texts = [current] + ([extra] if extra else [])
        path.write_text("\n\n".join(texts))
        fixture.write_text(
            json.dumps(
                {
                    "extractions": [
                        {
                            "text": text,
                            "extraction": observation
                            if i == 0
                            else {
                                "role": "example",
                                "introduced": [{"concept": "ratio", "surface": term}],
                            },
                        }
                        for i, text in enumerate(texts)
                    ]
                }
            )
        )
        options = []
        if arm:
            cache = tmp_path / "priors.json"
            cache.write_text(json.dumps(dict(version=1, arm=arm, entries=entries)))
            options = ["--profile-priors", str(cache)]
        code = cli.main(
            [
                "check",
                str(path),
                "--lang",
                language,
                "--config",
                str(config),
                "--backend",
                "replay",
                "--fixtures",
                str(fixture),
                "--format",
                "json",
                *options,
            ]
        )
        captured = capsys.readouterr()
        assert code in (0, 1), captured.err
        out = json.loads(captured.out)
        rows = out["texts"][0]["summary"]["reader_outcomes"]
        return out["diagnostics"], rows

    plain, rows = run(None, [])
    assert "profile_priors" not in rows[0]
    baseline_b, _ = run("B", [])
    assert baseline_b == plain
    warnings, b = run("B", [term_record])
    assert any(w["rule_id"] == "LOD002" and "free" in w["metrics"]["personas"] for w in warnings)
    assert b[0]["profile_priors"]["events"][0]["level"] == 2
    assert b[1]["profile_priors"]["events"][0]["source"] == "author"
    warnings, c = run("C", [term_record, prop_record])
    assert all("free" not in w["metrics"]["personas"] for w in warnings if w["rule_id"] == "LOD002")
    assert any("LOD002" in w["metrics"]["also"].get("explicit", []) for w in warnings)
    assert c[0]["profile_priors"]["events"][1]["status"] == "supported"
    assert c[1]["profile_priors"]["events"][1]["status"] == "explicit_unknown"
    assert c[2]["profile_priors"]["events"][0]["status"] == "unavailable"
    _, extended = run("C", [term_record, prop_record], suffix)
    for first, later in zip(c, extended, strict=True):
        assert first["profile_priors"]["events"] == [
            e for e in later["profile_priors"]["events"] if e["sentence"] == "s1"
        ]
    assert extended[1]["profile_priors"]["events"][-1]["source"] == "text"
    for modified, status in [
        (dict(scope="local"), "unresolved"),
        (dict(quote=goal), "unresolved"),
        (dict(item=premise + "!"), "unavailable"),
        (dict(goal=goal + "!"), "unavailable"),
        (dict(status="unfamiliar"), "unfamiliar"),
    ]:
        warnings, rows = run("C", [term_record, prop_record | modified])
        assert rows[0]["profile_priors"]["events"][1]["status"] == status
        assert any(
            w["rule_id"] == "LOD002" and "free" in w["metrics"]["personas"] for w in warnings
        )
