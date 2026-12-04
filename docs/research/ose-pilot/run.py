"""Replay the #64 offline annotation pilot. Pass the root of the pinned OSE checkout."""

import csv
import hashlib
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from statistics import mean, quantiles

import yaml

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.models import Extraction, Prerequisite, Reference
from brainlint.reader import word_count
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

HERE = Path(__file__).parent
NOVICE = {"LOD001", "LOD002", "LOD003", "MEM001"}


class StoryAnnotations:
    def __init__(self, terms, notes):
        self.terms = terms
        self.notes = notes

    def extract(self, sentence, context):
        n = int(sentence.id[1:])
        defined = set(self.notes["definitions"].get(n, []))
        introduced, used = [], []
        for term, aliases in self.terms.items():
            pattern = "|".join(re.escape(alias) for alias in sorted(aliases, key=len, reverse=True))
            match = re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", sentence.text, re.I)
            if match or term in defined:
                ref = Reference(concept=term, surface=match[0] if match else "", named=bool(match))
                (introduced if term in defined else used).append(ref)
        prerequisites = []
        if n in self.notes["bridges"]:
            concept, premise = self.notes["bridges"][n]
            prerequisites.append(
                Prerequisite(concept=concept, proposition=premise, stated_in_text=False)
            )
        repeated = self.notes["repeat"].get(n)
        role = "paraphrase" if repeated else ("definition" if defined else "claim")
        return Extraction(
            role=role,
            introduced=introduced,
            used=used,
            prerequisites=prerequisites,
            claims=[f"claim-{repeated or n}"],
        )


def run(root):
    notes = yaml.safe_load((HERE / "annotations.yaml").read_text())
    folders = root / "Texts-SeparatedByReadingLevel"
    ids = [
        {p.stem[:-4] for p in (folders / folder).glob("*.txt")} for folder in ("Ele-Txt", "Adv-Txt")
    ]
    eligible = ids[0] & ids[1]
    sample = sorted(eligible, key=lambda s: hashlib.sha256(("brainlint64/" + s).encode()).digest())[
        :6
    ]
    assert len(eligible) == 189 and set(notes) == set(sample)
    rows = []
    for story in sample:
        annotation = notes[story]
        terms = annotation["terms"]
        all_ids = {
            *terms,
            *(b[0] for level in ("ele", "adv") for b in annotation[level]["bridges"].values()),
        }
        readers = []
        for who, ceiling, floor in [("novice", 2, 0), ("expert", 4, 1)]:
            readers.append(
                dict(
                    id=who,
                    audience="primary" if who == "novice" else "secondary",
                    stereotype="general news reader" if who == "novice" else "subject specialist",
                    goal="Explain the main event and why it matters.",
                    load_ceiling=ceiling,
                    informativeness_floor=floor,
                    overlay={
                        cid: 2 if who == "expert" or cid in annotation["familiar"] else 0
                        for cid in all_ids
                    },
                )
            )
        cfg = load_config(
            overrides={
                "lang": "en",
                "personas": readers,
                "concepts": {
                    cid: {"label": terms.get(cid, [cid])[0], "aliases": terms.get(cid, [])[1:]}
                    for cid in all_ids
                },
            }
        )
        for level in ("ele", "adv"):
            p = folders / (level.title() + "-Txt") / f"{story}-{level}.txt"
            text = unicodedata.normalize("NFKC", p.read_text(encoding="utf-8-sig"))
            source = make_source("story.txt", text, "text")
            result = lint(source, cfg, StoryAnnotations(terms, annotation[level]), RuleDecider(cfg))
            counts = Counter()
            for step in result.analysis.steps:
                for reader in step.personas:
                    for signal in reader.decision.signals:
                        if reader.persona_id == "novice" and signal.rule_id in NOVICE:
                            counts[signal.rule_id] += 1
                        if reader.persona_id == "expert" and signal.rule_id == "RED001":
                            counts["expert"] += 1
                            counts["window"] += signal.variant == "window"
            rows.append(
                dict(
                    story=story,
                    level=level,
                    sentences=len(result.analysis.steps),
                    words=word_count(text),
                    novice=sum(counts[r] for r in NOVICE),
                    expert=counts["expert"],
                    window=counts["window"],
                    **{r: counts[r] for r in sorted(NOVICE)},
                )
            )
    return rows


def intervals(rows):
    pairs = list(zip(rows[::2], rows[1::2], strict=True))
    for metric in ("novice", "expert"):
        for unit, scale in (("sentences", 100), ("words", 1000)):
            deltas = [scale * (a[metric] / a[unit] - b[metric] / b[unit]) for a, b in pairs]
            rng = random.Random(64)
            samples = [mean(rng.choices(deltas, k=len(pairs))) for _ in range(10000)]
            bounds = quantiles(samples, n=40, method="inclusive")
            print(
                metric,
                unit,
                *(round(v, 3) for v in (mean(deltas), bounds[0], bounds[-1])),
                file=sys.stderr,
            )


if __name__ == "__main__":
    rows = run(Path(sys.argv[1]))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    intervals(rows)
