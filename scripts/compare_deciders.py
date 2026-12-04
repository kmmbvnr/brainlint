"""Research comparison for #24. Run from the repository root as a module."""

from collections import Counter, defaultdict
from pathlib import Path

import yaml

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import read_source
from tests.golden_runner import score

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/golden"
GOLDEN = ROOT / "tests/golden"
# Keep the two reordered CORS cases together, likewise the WAL variants.
TRAIN = {"en": {1, 2, 4, 5, 6}, "ru": {4, 5, 7, 8, 9}}


def split(case):
    lang, number, _ = case["id"].split("-", 2)
    return "fit" if int(number) in TRAIN[lang] else "test"


def cases():
    for lang in ("en", "ru"):
        for number in range(1, 11):
            (path,) = GOLDEN.glob(f"{lang}-{number:02}-*.yaml")
            yield yaml.safe_load(path.read_text())


def replay(case, decider_factory=RuleDecider, *, fixtures=FIXTURES):
    fixture = fixtures / (case["id"] + ".json")
    config = load_config(
        overrides={
            "lang": case["language"],
            "personas": case["personas"],
            "concepts": case["concepts"],
            "llm": {"backend": "replay", "fixtures": str(fixture)},
        }
    )
    result = lint(read_source(str(GOLDEN / case["text"])), config, decider=decider_factory(config))
    if [s.text for s in result.analysis.sentences] != [s["text"] for s in case["sentences"]]:
        raise ValueError(f"Sentence alignment failed for {case['id']}")
    return result


def soft_denominators(case):
    windows = set()
    for row in case["sentences"]:
        for persona, expected in row["expect"].items():
            lo, hi = expected.get("window", [row["n"], row["n"]])
            key = persona, lo, hi, expected["verdict"]
            if key not in windows:
                windows.add(key)
                if expected["strict"] == "soft":
                    yield expected["verdict"]


def baseline():
    totals = defaultdict(Counter)
    for case in cases():
        result = replay(case)
        counts, _ = score(case, result)
        soft = Counter(soft_denominators(case))
        for rule in sorted(set(counts) | set(soft)):
            counts[rule]["soft_total"] = soft[rule]
            totals[case["language"], split(case), rule].update(counts[rule])
    print("language,split,rule,hard_hits,hard_misses,false_positives,soft_agreements,soft_total")
    for (lang, partition, rule), c in sorted(totals.items()):
        print(
            lang,
            partition,
            rule,
            c["hit"],
            c["miss"],
            c["FP"],
            c["soft_total"] - c["soft"],
            c["soft_total"],
            sep=",",
        )


if __name__ == "__main__":
    baseline()
