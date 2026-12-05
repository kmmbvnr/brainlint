"""Rebuild public input prefixes, replay ordinary CLI and validate model evidence offline."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from brainlint.sources import read_source
from brainlint.splitter import split_source

HERE = Path(__file__).resolve().parent
README_RECORD = HERE.parent / "question-ownership/readme-record.json"


def blob(ref, path):
    return subprocess.check_output(["git", "show", f"{ref}:{path}"]).decode()


def inputs():
    pilot = json.loads(
        blob("2d61e01", "docs/research/question-answer-grounding/public-pilot/inputs.json")
    )
    rows = {
        f"P{i:02}": {
            "lang": row["lang"],
            "task": row["question"],
            "question": row["question"],
            "prefix": "\n\n".join(filter(None, [row["prefix"], row["question"], row["candidate"]])),
        }
        for i, row in enumerate(pilot)
    }
    lines = blob("bec9a56", "README.md").splitlines(keepends=True)
    for q, n in [
        ("How can I review this recorded version offline?", 61),
        ("How can I select the older recording format for an offline run?", 69),
    ]:
        rows[f"R{n}"] = {"lang": "en", "task": q, "question": q, "prefix": "".join(lines[:n])}
    fresh = json.loads(
        blob("1987097", "docs/research/question-answer-grounding/prefix-panel/inputs.json")
    )
    assert not (rows.keys() & fresh.keys())
    return rows | fresh


def ordinary(name, row, root):
    source = root / "text.md"
    cfg = root / "reader.yaml"
    source.write_text(row["prefix"])
    cfg.write_text(
        json.dumps(
            {
                "lang": row["lang"],
                "personas": [
                    {
                        "id": "reader",
                        "stereotype": "reader" if row["lang"] == "en" else "читатель",
                        "goal": row["task"],
                        "audience": "primary",
                        "load_ceiling": 5,
                        "informativeness_floor": 0,
                    }
                ],
            }
        )
    )
    if name in ("R61", "R69"):
        fixture = README_RECORD
    else:
        fixture = root / "record.json"
        _, sentences = split_source(read_source(str(source)))
        rows = []
        for sentence in sentences:
            text = sentence.text
            observation = {"role": "claim", "claims": [text]}
            if text.endswith("?"):
                observation = {
                    "role": "open_question",
                    "questions_opened": [{"id": sentence.id + ".q1", "text": text}],
                }
            rows.append({"text": text, "extraction": observation})
        fixture.write_text(json.dumps({"extractions": rows}))
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "brainlint",
            "check",
            str(source),
            "--config",
            str(cfg),
            "--backend",
            "replay",
            "--fixtures",
            str(fixture),
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        env={**os.environ, "BRAINLINT_OFFLINE": "1"},
    )
    if proc.returncode not in (0, 1):
        raise ValueError(proc.stderr or proc.stdout)
    out = json.loads(proc.stdout)
    return {
        "diagnostics": [
            {k: d[k] for k in ("rule_id", "start", "end", "line", "message")}
            for d in out["diagnostics"]
        ],
        "open": out["texts"][0]["summary"]["reader_outcomes"][0]["open_questions"],
    }


def anchor(text, quote):
    if not quote or text.count(quote) != 1:
        return None
    start = text.index(quote)
    return [start, start + len(quote)]


def validate(name, row, raw):
    try:
        value = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())[name]
        required = (
            "status",
            "answer_quote",
            "operation",
            "target",
            "direction",
            "first_action",
            "edit_quote",
            "advice",
            "reason",
        )
        assert all(isinstance(value[k], str) for k in required)
        assert value["status"] in ("answered", "open")
        assert value["first_action"] in ("keep", "supply", "move", "correct")
    except (AssertionError, ValueError, KeyError, TypeError):
        return {"error": "invalid response"}
    evidence = anchor(row["prefix"], value["answer_quote"])
    edit = anchor(row["prefix"], value["edit_quote"])
    return value | {
        "answer_span": evidence,
        "edit_span": edit,
        "accepted_closed": value["status"] == "answered" and evidence is not None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = json.loads((HERE / "responses.json").read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        result = {
            k: {"ordinary": ordinary(k, v, Path(tmp)), "model": validate(k, v, raw[k])}
            for k, v in inputs().items()
        }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
