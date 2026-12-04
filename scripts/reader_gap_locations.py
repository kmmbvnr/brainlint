"""Audit shipped LOD002 location accuracy against existing #8 labels, offline."""

import json

import yaml

from scripts.compare_deciders import GOLDEN, replay


def audit():
    for path in sorted(GOLDEN.glob("*.yaml")):
        case = yaml.safe_load(path.read_text())
        result = replay(case)
        flags = {
            (reader, int(d.metrics["sentence"][1:]))
            for d in result.diagnostics
            if d.rule_id == "LOD002"
            for reader in d.metrics.get("personas", [])
        }
        for row in case["sentences"]:
            n = row["n"]
            for reader, label in row["expect"].items():
                step = result.analysis.steps[n - 1]
                decision = next(p.decision for p in step.personas if p.persona_id == reader)
                print(
                    json.dumps(
                        {
                            "document": case["id"],
                            "sentence": n,
                            "reader": reader,
                            "strict": label["strict"],
                            "verdict": label["verdict"],
                            "window": label.get("window", [n, n]),
                            "reported": (reader, n) in flags,
                            "unstated_candidates": [
                                p.concept
                                for p in step.extraction.prerequisites
                                if not p.stated_in_text
                            ],
                            "signals": [s.rule_id for s in decision.signals],
                            "candidates": [s.rule_id for s in decision.candidates],
                        }
                    )
                )


if __name__ == "__main__":
    audit()
