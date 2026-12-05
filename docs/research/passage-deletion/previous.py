"""Replay historical controls and exact recorded Decisions against the current CLI."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from replay import trial

from scripts.editorial_focus import DATA, GOALS, RECORDS
from scripts.publication_transfer import CASES
from scripts.publication_transfer import DATA as PUBLIC


def recorded_cases():
    cases = [
        *json.loads((DATA / "cases.json").read_text()),
        json.loads((DATA / "holdout.json").read_text()),
    ]
    for case in cases:
        name = case["id"]
        if name == "scale":
            people = [
                {
                    "id": pid,
                    "stereotype": st,
                    "goal": "Record a correct shipping weight.",
                    "overlay": {"tare": level},
                }
                for pid, st, level in [
                    ("novice", "First-day dispatcher unfamiliar with tare.", 0),
                    ("experienced", "Dispatcher who routinely calculates net weight.", 3),
                ]
            ]
        else:
            people = [{"id": pid, "stereotype": pid, "goal": goal} for pid, goal in GOALS.items()]
        for p in people:
            p.update(load_ceiling=3, informativeness_floor=0)
        people[0]["audience"] = "primary"
        cfg = {"personas": people, "rules": {"RED002": {"enabled": True}}}
        if name == "scale":
            cfg["concepts"] = {"tare": {"label": "tare"}}
        fixture = {
            "extractions": [
                {"text": s, "extraction": {"role": role, "claims": [] if role == "filler" else [s]}}
                for s, role, *_ in case["rows"]
            ],
            "goal_responses": json.loads(RECORDS.read_text()),
        }
        yield name, "\n\n".join(row[0] for row in case["rows"]), cfg, fixture


def run_all(dest, work):
    results = {}
    old = json.loads(Path("qa/samples/passage-edits/cases.json").read_text())["cases"]
    for name, text, cfg, fixture in [
        *((k, v["text"], v["config"], v["fixture"]) for k, v in old.items()),
        *recorded_cases(),
    ]:
        source = work / (name + ".md")
        source.write_text(text)
        results[name] = trial(source, cfg, fixture, dest / name, work)
    for name in CASES:
        source = PUBLIC / "texts" / name
        cfg = yaml.safe_load((PUBLIC / (name.split("-")[0] + ".yaml")).read_text())
        fx = json.loads((PUBLIC / "records" / (source.stem + ".json")).read_text())
        results[name] = trial(source, cfg, fx, dest / name, work)
    return results


if __name__ == "__main__":
    os.environ["BRAINLINT_OFFLINE"] = "1"
    dest = Path(sys.argv[1])
    with TemporaryDirectory() as tmp:
        results = run_all(dest, Path(tmp))
    (dest / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
