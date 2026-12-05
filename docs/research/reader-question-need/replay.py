"""Replay both ownership arms under shipped and diagnostic-only display thresholds."""

import argparse
import json
import tempfile
from pathlib import Path

from measure import measure

HERE = Path(__file__).resolve().parent


def replay(full=False):
    files = json.loads((HERE / "panel.json").read_bytes())
    labels = json.loads((HERE / "coding.json").read_bytes())
    output = {}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name, content in files.items():
            assert Path(name).name == name
            (root / name).write_text(content)
        for case in json.loads(files["manifest.json"]).values():
            src, fixture = root / case["source"], root / case["record"]
            for setup in case["configs"]:
                cfg = json.loads(files[setup])
                results = {}
                for setting in ("default", "sensitivity"):
                    if setting == "sensitivity":
                        cfg["windows"] = {"min_section_sentences": 1}
                        cfg["rules"] = {"QUD003": {"params": {"max_open_questions": 2}}}
                    config = root / "current.yaml"
                    config.write_text(json.dumps(cfg))
                    evidence = {}

                    def relation(
                        reader, step, question, *, concepts=cfg["concepts"], evidence=evidence
                    ):
                        goal = labels["goal"].get(reader.goal)
                        asked = labels["question"].get(question.text)
                        mastery = reader.overlay.get(asked)
                        prior = concepts.get(asked)
                        if goal is None or asked is None:
                            status = "uncertain"
                        elif goal != asked:
                            status = "outside"
                        elif prior and mastery is not None and mastery >= 2:
                            status = "covered"
                        else:
                            status = "needed"
                        evidence[question.id] = {
                            "goal": reader.goal,
                            "question": question.text,
                            "prior": prior,
                            "overlay": mastery,
                            "status": status,
                        }
                        return status

                    a = measure(src, fixture, config, cfg["lang"], full=full)
                    b = measure(src, fixture, config, cfg["lang"], relation, full=full)
                    identity = measure(
                        src, fixture, config, cfg["lang"], lambda *_: "uncertain", full=full
                    )
                    assert a["advice"] == identity["advice"] and a["author"] == b["author"]
                    a["personal_history"] = identity["personal_history"]
                    results[setting] = {"shared": a, "personal": b, "evidence": evidence}
                output[Path(setup).stem] = results
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    print(json.dumps(replay(parser.parse_args().full), indent=2, ensure_ascii=False))
