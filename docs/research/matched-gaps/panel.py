"""Generate matched readings, frozen expectations and masked first-reading ballots."""

import csv
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from scripts.panel_audit import Row, check  # noqa: E402

VARIANTS = ("missing", "early", "irrelevant", "late", "guess", "preview")
ROLES = {
    "en": ("New to this kind of task", "Experienced in this kind of task"),
    "ru": ("Впервые решает такую задачу", "Имеет большой опыт решения таких задач"),
}


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def readings():
    with (HERE / "topics.tsv").open() as f:
        for t in csv.DictReader(f, delimiter="\t"):
            assert len({len(t[k].split()) for k in ("link", "unrelated", "guess")}) == 1
            lang = t["lang"]
            for variant in VARIANTS:
                lines = t["context"].split("|")
                if variant == "early":
                    lines.append(t["link"])
                lines.append(t["opening"])
                if variant in ("irrelevant", "guess"):
                    lines.append(t["unrelated" if variant == "irrelevant" else "guess"])
                lines.append(t["preview" if variant == "preview" else "use"])
                focus = len(lines)
                if variant in ("late", "preview"):
                    lines.append(t["link"])
                if variant == "preview":
                    lines.append(t["use"])
                lines.append(t["tail"])
                for role, stereotype in enumerate(ROLES[lang]):
                    for known in (False, True):
                        # A separate piece of background knowledge, never a label or negative cue.
                        prior = t["link"] if known else t["prior"]
                        reader = dict(stereotype=stereotype, goal=t["goal"], prior=prior)
                        gap = not known and variant not in ("early", "preview")
                        # A conjecture can mislead even a reader who knows the local rule.
                        uncertain = variant == "guess"
                        action = "preserve"
                        if uncertain:
                            action = "check conjecture and request verified support"
                        elif gap:
                            action = "move explanation" if variant == "late" else "request link"
                        yield dict(
                            case=f"{t['id']}-{variant}-{role}-{int(known)}",
                            topic=t["id"],
                            rule=t["rule"],
                            lang=lang,
                            family=t["family"],
                            variant=variant,
                            role=role,
                            known=known,
                            reader=reader,
                            lines=lines,
                            focus=focus,
                            gap=gap,
                            uncertain=uncertain,
                            first=focus if gap else None,
                            resolution=focus + 1 if variant in ("late", "preview") else None,
                            evidence=lines[:focus],
                            repair=t["link"] if gap else None,
                            action=action,
                            primary=variant == "missing" and not known and role == int(t["id"]) % 2,
                        )


def audit(cases, repeats=300):
    reports = {}
    for rule in ("LOD002", "LOD003"):
        for lang in ("en", "ru", "both"):
            subset = [x for x in cases if x["rule"] == rule and lang in (x["lang"], "both")]
            random.Random(438).shuffle(subset)
            for stage in ("prefix", "edit"):
                rows = [
                    Row(
                        group=x["topic"],
                        text="\n".join(x["evidence"] if stage == "prefix" else x["lines"]),
                        profile=x["reader"]["stereotype"],
                        positive=x["gap"],
                        line=x["first"],
                    )
                    for x in subset
                    if stage == "prefix" or not x["uncertain"]
                ]
                r = check(rows, repeats=repeats)
                reports[rule + "-" + lang + "-" + stage] = r
    return reports


if __name__ == "__main__":
    cases = list(readings())
    assert len(cases) == len({c["case"] for c in cases}) == 384
    for name, r in audit(cases, int(sys.argv[1]) if sys.argv[1:] else 300).items():
        print(
            name,
            r["review"],
            r["warnings"],
            {
                k: round(v["balanced_accuracy"], 3)
                for k, v in r["controls"].items()
                if k in ("length", "profile", "combined", "order")
            },
            r["combined_shuffle"],
        )


def ballots(cases, seed):
    """Send identical inputs once. Collect first exposures before any related explanations."""
    ordered = sorted(
        cases,
        key=lambda c: (
            c["known"],
            c["variant"] not in ("missing", "late"),
            c["variant"] == "early",
        ),
    )
    packs = [dict() for _ in range(3)]
    for c in ordered:
        pack = (
            2
            if c["known"] or c["variant"] == "early"
            else int(c["variant"] not in ("missing", "late"))
        )
        data = dict(reader=c["reader"], sentences=c["evidence"])
        token = digest(str(seed) + encode(data))[:12]
        packs[pack][token] = data
    for pack in packs:
        yield {k: pack[k] for k in sorted(pack)}


def freeze():
    cases = list(readings())
    for seed in (724, 915):
        for i, pack in enumerate(ballots(cases, seed), 1):
            (HERE / f"blind-{seed}-{i}.jsonl").write_text(
                "".join(encode([k, v]) + "\n" for k, v in pack.items())
            )
    (HERE / "key.jsonl").write_text("".join(encode(c) + "\n" for c in cases))
