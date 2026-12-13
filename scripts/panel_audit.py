"""Offline structural controls for binary reading panels. See docs/research/panel-audit."""

import argparse
import itertools
import json
import random
import re
import runpy
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

from tests.editorial_score import Mark, score

ROOT = Path(__file__).resolve().parents[1] / "docs/research"
K3 = "luna-k3-validation"
SHORT = "reader-verified-shortening-v2"
LABEL = re.compile(
    r"(?:^|[^a-z])(positive|negative|control|safe|breaks|harmful|filler|clean|expert_only|silence)(?:[^a-z]|$)",
    re.I,
)


@dataclass(frozen=True)
class Row:
    group: str
    text: str
    positive: bool
    profile: str = ""
    position: int | None = None
    filename: str = ""
    line: int | None = None

    def __post_init__(self):
        if not all(
            isinstance(x, str) for x in (self.text, self.profile, self.group, self.filename)
        ):
            raise ValueError("Group, text, profile and filename must be strings")
        if not self.group.strip() or not self.text.strip() or type(self.positive) is not bool:
            raise ValueError("Expected source group, text and binary label")
        for n in (self.position, self.line):
            if n is not None and (type(n) is not int or n < 1):
                raise ValueError("Positions and lines start at one")

    @property
    def words(self):
        return len(self.text.split())


def weights(train):
    # Integer multiples of inverse class frequency, fixed across the entire fold.
    pos = sum(r.positive for r in train)
    return (pos or 1, len(train) - pos or 1)


def majority(rows, weight):
    pos = sum(r.positive for r in rows)
    return pos * weight[1] > (len(rows) - pos) * weight[0]


def stump(train, weight):
    """Minimize weighted training errors. Ties favor the lower threshold."""
    counts = defaultdict(lambda: [0, 0])
    for r in train:
        counts[r.words][r.positive] += weight[r.positive]
    lengths = sorted(counts)
    if len(lengths) == 1:
        value = majority(train, weight)
        return lambda r: value
    left = [0, 0]
    right = [sum(v[c] for v in counts.values()) for c in (0, 1)]
    choices = []
    for lo, hi in itertools.pairwise(lengths):
        for c in (0, 1):
            left[c] += counts[lo][c]
            right[c] -= counts[lo][c]
        choices.append(
            (min(left) + min(right), (lo + hi) / 2, left[1] > left[0], right[1] > right[0])
        )
    _, cut, a, b = min(choices)
    return lambda r: a if r.words <= cut else b


def metrics(pairs):
    tp = sum(y and pred for y, pred in pairs)
    tn = sum(not y and not pred for y, pred in pairs)
    pos = sum(y for y, _ in pairs)
    neg = len(pairs) - pos
    return dict(
        tp=tp,
        tn=tn,
        fp=neg - tn,
        fn=pos - tp,
        correct=tp + tn,
        balanced_accuracy=(tp / pos + tn / neg) / 2 if pos and neg else None,
    )


def audit(rows):
    groups = defaultdict(list)
    sources = {}
    flags = set()
    warnings = set()
    for r in rows:
        groups[r.group].append(r)
        normalized = " ".join(r.text.casefold().split())
        if sources.setdefault(normalized, r.group) != r.group:
            flags.add("same text across groups")
        if LABEL.search(r.filename) or LABEL.search(r.group):
            warnings.add("label-like filename or ID")
    if len(groups) < 2:
        raise ValueError("Need at least two independent source groups")
    predictions = defaultdict(list)
    folds = {}
    for group, test in groups.items():
        train = [r for r in rows if r.group != group]
        folds[group] = {"test": len(test), "positive": sum(r.positive for r in test)}
        weight = weights(train)
        length = stump(train, weight)
        combined = {}
        for i, r in enumerate(test):
            peers = [t for t in train if t.profile == r.profile]
            positions = [t for t in train if t.position == r.position]
            same = [t for t in peers if t.position == r.position]
            pair = r.profile, r.position
            if pair not in combined:
                combined[pair] = stump(same or peers or train, weight)
            ordered = [items[i] for g, items in groups.items() if g != group and len(items) > i]
            guesses = dict(
                silent=False,
                flag=True,
                majority=sum(t.positive for t in train) * 2 > len(train),
                length=length(r),
                position=majority(positions or train, weight),
                profile=majority(peers or train, weight),
                combined=combined[pair](r),
                order=majority(ordered or train, weight),
            )
            for name, pred in guesses.items():
                predictions[name].append((r.positive, pred))
    results = {k: metrics(v) for k, v in predictions.items()}
    for name, m in results.items():
        if m["balanced_accuracy"] is None:
            flags.add("missing class")
        elif m["balanced_accuracy"] >= 0.8:
            (warnings if name == "order" else flags).add(name)
    counts = sorted({v["positive"] for v in folds.values()})
    if len(counts) == 1:
        warnings.add("fixed positive count")
    lines = Counter(r.line for r in rows if r.positive and r.line is not None)
    if len(lines) == 1:
        warnings.add("fixed target line")
    return dict(
        n=len(rows),
        folds=folds,
        positive_counts=counts,
        target_lines=dict(lines),
        controls=results,
        review=sorted(flags),
        warnings=sorted(warnings),
        status="review" if flags else "pass",
    )


def read(path):
    return json.loads(path.read_bytes())


def archived(folder):
    panel = read(folder / "panel.json")
    key = read(folder / "panel-key.json")
    if "passages" in panel:
        for p in panel["passages"]:
            sentences = [s for s in p["text"].splitlines() if s.strip() and not s.startswith("#")]
            for i, sentence in enumerate(sentences, 1):
                name = f"{p['id']}__s{i}"
                label = key["ablations"][name]["label"]
                if label != "disagreed":
                    yield Row(
                        p["id"], sentence, label == "breaks_reader", position=i, filename=name
                    )
        return
    topics = {t["id"]: t for t in panel["topics"]}
    for name, entry in key.get("readings", key).items():
        if entry.get("expect") == "optional_info":
            continue
        topic, variant, reader = name.split("__")
        text = topics[topic]["variants"][variant]
        if isinstance(text, dict):
            text = text["text"]
        line = entry.get("expected_line", entry.get("line"))
        if entry.get("expected_lines"):
            line = entry["expected_lines"][0]
        positive = entry.get("needs_edit", entry.get("expect") in ("finding", "RED001"))
        yield Row(topic, text, positive, profile=reader, filename=name, line=line or None)


def reproduce():
    rows = list(archived(ROOT / K3))
    raw = read(ROOT / K3 / "panel-key.json")
    predictions = {}
    marks = {}
    for row in rows:
        train = [t for t in rows if t.group != row.group and t.profile == "novice"]
        positives = [t for t in train if t.positive]
        threshold = (
            max(t.words for t in positives) + min(t.words for t in train if not t.positive)
        ) / 2
        line = Counter(t.line for t in positives).most_common(1)[0][0]
        fire = row.profile == "novice" and row.words < threshold
        predictions[row.filename] = dict(
            line=line if fire else 0, rule=None, reason="", edit="", usd=0, latency_s=0
        )
        marks[row.filename] = (
            [Mark(row.line, raw[row.filename]["expected_rule"])] if row.positive else []
        )
    legacy = runpy.run_path(str(ROOT / K3 / "run_k3.py"))["score_run"](predictions, raw)
    shipped = read(ROOT / SHORT / "sealed-results.json")["part_a"]["comparative_k2"]["metrics"]
    return {
        "359": {"legacy": legacy, "corrected": score(marks, predictions)},
        "426": {
            "shipped_correct": shipped["tp_blocked_break"] + shipped["tn_allowed_safe"],
            "position": audit(list(archived(ROOT / SHORT)))["controls"]["position"],
        },
    }


def check(rows, repeats=300):
    """Refit the controls under label shuffles preserving topic and reader counts."""
    report = audit(rows)
    observed = report["controls"]["combined"]["balanced_accuracy"]
    if observed is None:
        return report
    blocks = defaultdict(list)
    for i, row in enumerate(rows):
        blocks[row.group, row.profile].append(i)
    rng = random.Random(434)
    hits = 0
    for _ in range(repeats):
        shuffled = list(rows)
        for indices in blocks.values():
            labels = [rows[i].positive for i in indices]
            rng.shuffle(labels)
            for i, label in zip(indices, labels, strict=True):
                shuffled[i] = replace(rows[i], positive=label)
        control = audit(shuffled)["controls"]["combined"]
        hits += control["balanced_accuracy"] >= observed
    report["combined_shuffle"] = dict(at_least=hits, trials=repeats, seed=434)
    return report


def inventory():
    return {
        p.parent.name: check(list(archived(p.parent)))
        for p in sorted(ROOT.glob("*/panel-key.json"))
        if p.parent.name != "lod003-edit-consistency"
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, nargs="?")
    args = parser.parse_args()
    if args.panel:
        try:
            data = read(args.panel)
            if not isinstance(data, list):
                raise ValueError("Expected a JSON array")
            result = check([Row(**r) for r in data])
        except (ValueError, TypeError, OSError) as exc:
            parser.error(str(exc))
    else:
        result = dict(reproduction=reproduce(), panels=inventory())
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(result.get("status") == "review")


if __name__ == "__main__":
    raise SystemExit(main())
