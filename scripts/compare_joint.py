"""Compare the integrated default and opt-in deciders on #24's frozen first repetition.

The research adapter intentionally transfers observations by case, sentence ordinal and
reader layout. It never imports old probabilities into the production request cache.
Run with BRAINLINT_OFFLINE=1 uv run python -m scripts.compare_joint.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict

import yaml

from brainlint.config import load_config
from brainlint.goals import probability
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import read_source
from scripts.record_decisions import decision_cost, read_records
from tests.golden_runner import ROOT, score

METHODS = {rid: {"params": {"method": "decisions"}} for rid in ("LOD003", "RED001", "MIS001")}


class Historical:
    def __init__(self, case_id, records):
        self.case_id = case_id
        self.records = records
        self.requests = 0
        self.cost = 0.0
        self.ordinals = Counter()

    def answers(self, body, names, description):
        readers = json.loads(body["input"])["readers"]
        layout = "shared" if len(readers) > 1 else next(iter(readers))
        # Each expanded recording has one request per layout for every sentence, in order.
        self.ordinals[layout] += 1
        r = self.records[self.case_id, self.ordinals[layout], layout]
        self.requests += 1
        self.cost += decision_cost(r["usage"])
        return {name: probability(r, name) for name in names}

    def summary(self):
        # Billed usage is zero in this offline run. Recorded traffic is reported separately.
        return dict(
            calls=0,
            cache_hits=0,
            input_tokens=0,
            cached_input_tokens=0,
            output_tokens=0,
            estimated_cost_usd=0,
            replayed=self.requests,
        )


def winners(analysis):
    for step in analysis.steps:
        for reader in step.personas:
            yield next(
                (
                    s.rule_id
                    for s in reader.decision.signals
                    if not s.variant and s.rule_id not in ("QUD002", "QUD003")
                ),
                "ok",
            )


def main():
    records = {
        tuple(r["key"][:3]): r["response"] for r in read_records(expanded=True) if r["key"][3] == 1
    }
    totals = defaultdict(lambda: defaultdict(Counter))
    changes = Counter()
    requests = 0
    cost = 0.0
    for path in sorted((ROOT / "golden").glob("*.yaml")):
        case = yaml.safe_load(path.read_text())
        source = read_source(str(path.parent / case["text"]))
        settings = {
            "lang": case["language"],
            "personas": case["personas"],
            "concepts": case["concepts"],
            "llm": {
                "backend": "replay",
                "fixtures": str(ROOT / "fixtures/golden" / (path.stem + ".json")),
            },
        }
        baseline = lint(source, load_config(overrides=settings))
        config = load_config(
            overrides={**settings, "rules": {**METHODS, "RED002": {"enabled": True}}}
        )
        historical = Historical(path.stem, records)
        joint = lint(source, config, decider=RuleDecider(config, historical))
        requests += historical.requests
        cost += historical.cost
        for mode, result in [("code", baseline), ("joint", joint)]:
            for rule, counts in score(case, result)[0].items():
                totals[mode][rule].update(counts)
        changes.update(
            (a, b)
            for a, b in zip(winners(baseline.analysis), winners(joint.analysis), strict=True)
            if a != b
        )
    print("| Rule | Code hits/misses/FP | Joint hits/misses/FP |")
    print("|---|---:|---:|")
    for rule in sorted(totals["code"].keys() | totals["joint"].keys()):
        cells = [
            "/".join(str(totals[mode][rule][k]) for k in ("hit", "miss", "FP"))
            for mode in ("code", "joint")
        ]
        print(f"| {rule} | {cells[0]} | {cells[1]} |")
    print(f"\nRecorded requests: {requests}. Recorded cost: ${cost:.6f}.")
    print(f"Changed per-reader sentence winners: {sum(changes.values())}/432.")
    for (old, new), count in changes.most_common():
        print(f"{old} → {new}: {count}")


if __name__ == "__main__":
    main()
