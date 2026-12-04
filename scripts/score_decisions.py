"""Score the frozen #24 response recordings without network access."""

import argparse
import csv
from collections import Counter, defaultdict
from types import SimpleNamespace

from brainlint.rules.decider import PRIORITY, RuleDecider
from scripts.compare_deciders import FIXTURES, replay, soft_denominators, split
from scripts.record_decisions import OUT, all_cases, read_records
from tests.golden_runner import score

PERSONAS = ("novice", "target", "expert")
LAYOUTS = ("shared", "individual")
RULES = (*PRIORITY[:-1], "RED002", "RED001")


def partition(case, expanded):
    lang, number, _ = case["id"].split("-", 2)
    if expanded and int(number) > 10:
        extra_fit = {"en": {11, 12}, "ru": {13, 14, 15}}
        return "fit" if int(number) in extra_fit[lang] else "test"
    if case["phenomenon"] == "RED002":
        return "fit" if case["language"] == "en" else "test"
    return split(case)


def inputs(case, expanded):
    code = {}
    gates = {}
    supplement = not expanded and case["phenomenon"] == "RED002"

    class Capture(RuleDecider):
        def decide(self, sentence, extraction, persona, state):
            decision = super().decide(sentence, extraction, persona, state)
            flags = set()
            if abs(state.load(extraction) - persona.load_ceiling) <= 1:
                flags.add("LOD001")
            if extraction.misconceptions:
                flags.add("MIS001")
            if extraction.role == "mechanism":
                flags.add("QUD001")
            if extraction.role in ("filler", "paraphrase"):
                flags.add("RED001")
            if supplement:
                flags = {"RED002"} if extraction.role != "instruction" else set()
            if expanded and extraction.role != "instruction":
                flags.add("RED002")
            key = len(code) // len(PERSONAS) + 1, persona.id
            code[key] = (
                set() if supplement else {s.rule_id for s in decision.signals} | set(decision.also)
            )
            gates[key] = flags
            return decision

    result = replay(case, Capture, fixtures=OUT / "supplement" if supplement else FIXTURES)
    return result.analysis, code, gates


def measurements(case, analysis, predictions):
    # The normal linter emits one sentence-span diagnostic for each winner.
    diagnostics = []
    for (n, persona), rule in predictions.items():
        if rule != "ok":
            start, end = analysis.sentences[n - 1].span
            diagnostics.append(
                SimpleNamespace(start=start, end=end, metrics={"personas": [persona]}, rule_id=rule)
            )
    return score(case, SimpleNamespace(analysis=analysis, diagnostics=diagnostics))[0]


def probabilities(records):
    p = {}
    for row in records:
        case, n, layout, rep = row["key"]
        mode = "shared" if layout == "shared" else "individual"
        for answer in row["response"]["answers"]:
            person, rule = answer["name"].split("_")
            key = case, mode, rep, n, person, rule
            if key in p or answer["type"] not in {"predicate", "refusal"}:
                raise ValueError(key)
            p[key] = -1 if answer["type"] == "refusal" else answer["probability"]
    return p


def fit(data, p, layout, expanded):
    thresholds = {}
    for rule in RULES:
        best = None
        for t in (0.25, 0.5, 0.75, 0.9, 0.99, 1.0, 1.01):
            count = Counter()
            for case, analysis, code, _ in data:
                if partition(case, expanded) != "fit":
                    continue
                if not expanded and (rule == "RED002") != (case["phenomenon"] == "RED002"):
                    continue
                pred = {
                    (n, persona): rule
                    for n, persona in code
                    if p[case["id"], layout, 1, n, persona, rule] >= t
                }
                count.update(measurements(case, analysis, pred)[rule])
            # Fit one predicate at a time with #23 window and alternatives semantics.
            # Missing hard positives: retain a prespecified default.
            if not count["hit"] + count["miss"]:
                thresholds[rule] = 0.5
                break
            denom = 2 * count["hit"] + count["miss"] + count["FP"]
            quality = (2 * count["hit"] / denom, -count["FP"], -abs(t - 0.5))
            if best is None or quality > best:
                best = quality
                thresholds[rule] = t
    return thresholds


def write_csv(name, header, rows):
    with (OUT / name).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def main(expanded):
    prefix = "expanded-" if expanded else ""
    records = list(read_records(expanded))
    p = probabilities(records)
    data = [(case, *inputs(case, expanded)) for case in all_cases(expanded)]
    limits = {layout: fit(data, p, layout, expanded) for layout in LAYOUTS}
    write_csv(
        prefix + "thresholds.csv",
        "layout rule threshold",
        ((layout, rule, t) for layout, rules in limits.items() for rule, t in rules.items()),
    )
    counts = defaultdict(Counter)
    traffic = defaultdict(Counter)
    for case, analysis, code, gates in data:
        supplement = not expanded and case["phenomenon"] == "RED002"
        rules = RULES if expanded else (["RED002"] if supplement else PRIORITY)
        first = {}
        for method in ("code", *LAYOUTS, "hybrid"):
            layout = "shared" if method == "hybrid" else method
            for rep in (1, 2):
                pred = {}
                for (n, reader), base in code.items():
                    winning = []
                    for rule in rules:
                        model = method in LAYOUTS or (
                            method == "hybrid" and rule in gates[n, reader]
                        )
                        active = (
                            p[case["id"], layout, rep, n, reader, rule] >= limits[layout][rule]
                            if model
                            else rule in base
                        )
                        if active:
                            winning.append(rule)
                    pred[n, reader] = winning[0] if winning else "ok"
                group = (
                    "expanded" if expanded else ("RED002" if supplement else "baseline"),
                    case["language"],
                    partition(case, expanded),
                    method,
                )
                if rep == 1:
                    first[method] = pred
                cm = measurements(case, analysis, pred)
                soft = Counter(soft_denominators(case))
                for rule in sorted({*rules, *cm, *soft, "ok"}):
                    row = counts[(*group, rep, rule)]
                    row.update(cm[rule])
                    row["soft_total"] += soft[rule]
                    row["cells"] += len(pred)
                    row["flips"] += sum(
                        (first[method][k] == rule) != (v == rule) for k, v in pred.items()
                    )
                for record in records:
                    cid, n, req, repeat = record["key"]
                    if cid != case["id"] or repeat != rep or method == "code":
                        continue
                    if (req == "shared") != (layout == "shared"):
                        continue
                    if method == "hybrid" and not any(gates[n, who] for who in PERSONAS):
                        continue
                    totals = traffic[(*group, rep)]
                    totals["calls"] += 1
                    totals["ms"] += record["ms"]
                    usage = record["response"]["usage"]
                    details = usage["input_tokens_details"]
                    tokens = usage["input_tokens"]
                    cached, writes = details["cached_tokens"], details["cache_write_tokens"]
                    totals["usd"] += (
                        (tokens - cached - writes) * 0.1 + cached * 0.01 + writes * 0.125
                    ) / 1e6
                traffic[(*group, rep)]["sentences"] += len(analysis.sentences)
    write_csv(
        prefix + "scores.csv",
        "dataset lang split method run rule hard_hits hard_misses fp "
        "soft_agree soft_total flips cells",
        (
            (
                *key,
                c["hit"],
                c["miss"],
                c["FP"],
                c["soft_total"] - c["soft"],
                c["soft_total"],
                c["flips"],
                c["cells"],
            )
            for key, c in sorted(counts.items())
        ),
    )
    write_csv(
        prefix + "traffic.csv",
        "dataset lang split method run sentences calls usd seconds",
        (
            (*key, c["sentences"], c["calls"], round(c["usd"], 9), round(c["ms"] / 1000, 4))
            for key, c in sorted(traffic.items())
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expanded", action="store_true")
    main(parser.parse_args().expanded)
