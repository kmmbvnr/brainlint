"""Materialize supplied-signal controls and try the CLI's displayed cuts on copies."""

import json
import subprocess
import sys
from pathlib import Path


def replay(folder, name, text, config, fixture):
    article = folder / name
    article.write_text(text)
    profile = folder / (name + ".yaml")
    profile.write_text(json.dumps(config, ensure_ascii=False))
    recording = folder / (name + ".json")
    recording.write_text(json.dumps(fixture, ensure_ascii=False))
    args = [
        sys.executable,
        "-m",
        "brainlint",
        "check",
        str(article),
        "--config",
        str(profile),
        "--lang",
        config["lang"],
        "--backend",
        "replay",
        "--fixtures",
        str(recording),
        "--format",
        "json",
        "--passage-review",
    ]
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode not in (0, 1) or not proc.stdout:
        raise RuntimeError(proc.stderr)
    summary = json.loads(proc.stdout)["texts"][0]["summary"]
    actions = []
    for item in summary["passage_review"]:
        anchor = item["thought"]
        actions.append((item["reader"], item["action"], anchor["line"]))
        if item["action"] == "cut":
            start, end = anchor["start"], anchor["end"]
            assert text[start:end] == anchor["text"]
            (folder / f"{name}.{item['reader']}-{start}.edited").write_text(
                text[:start] + text[end:]
            )
    print(name, summary["passage_review_status"], actions)


def supplied(lang, goal, rows, roles, selected, token=""):
    config = {
        "lang": lang,
        "personas": [
            {
                "id": "target",
                "stereotype": "novice",
                "goal": goal,
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
        ],
    }
    extractions = []
    for i, (line, role) in enumerate(zip(rows, roles, strict=True)):
        refs = [{"concept": "new:replacement", "surface": token}] if token and i in (1, 4) else []
        extractions.append({"text": line, "extraction": {"role": role, "used": refs}})
    signals = [{"text": rows[i], "rule_id": "RED002", "persona_id": "target"} for i in selected]
    return config, {"extractions": extractions, "signals": signals}


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    frozen = json.loads(Path(__file__).with_name("frozen.json").read_text())
    for lang, case in frozen.items():
        for claim, after in [("required", "after"), ("removable", "control_after")]:
            rows = [case["before"], case[claim], case[after]]
            opts = supplied(lang, case["goal"], rows, ["instruction", "claim", "instruction"], [1])
            replay(folder, f"{lang}-{claim}.md", "\n\n".join(rows) + "\n", *opts)

    cases = json.loads(Path("docs/research/passage-continuity/controls.json").read_text())
    case = next(case for case in cases if case["lang"] == "ru")
    for name, last, token in [
        ("explicit", case["next"], case["token"]),
        ("indirect", "Внесите его номер в журнал пломбы.", ""),
    ]:
        rows = [case[key] for key in ("before", "note", "claim", "example")] + [last]
        heading = case["heading"]
        text = f"{rows[0]}\n\n.. note::\n    {rows[1]}\n\n{heading}\n{'=' * len(heading)}\n\n"
        opts = supplied(
            "ru",
            case["goal"],
            rows,
            ["instruction", "instruction", "claim", "example", "instruction"],
            [2, 3],
            token,
        )
        replay(folder, f"ru-original-{name}.rst", text + "\n\n".join(rows[2:]), *opts)

    legacy = json.loads(Path("qa/samples/passage-edits/cases.json").read_text())
    for name in ("en-aside", "ru-aside"):
        case = legacy["cases"][name]
        replay(folder, name + ".md", case["text"], case["config"], case["fixture"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
