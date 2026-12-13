"""Score the fixed assignments, keeping response failures and unreviewed edits explicit."""

import json
import math
import random
import statistics
from collections import Counter, defaultdict

from actions import SEEDS, pack, proposal, ratings, records
from breakdown import groups, stability, variation
from panel import HERE, digest, encode, readings
from run import ARMS, verify

from tests.editorial_score import Mark, Review, score


def ballots_for(item, votes):
    return [votes[s][digest(str(s) + encode(item))[:16]][:5] for s in SEEDS]


def review(item, votes, mark):
    if votes is None:
        return None
    a, b = ballots_for(item, votes)
    if a[4] == b[4] == "yes":
        return Review(False, False, True, mark)
    if a != b or "uncertain" in a:
        return None
    return Review(a[1] == "yes", all(a[i] == "yes" for i in (0, 2, 3)), False, mark)


def result(c, data, votes):
    if data is None or data.get("error"):
        return None
    findings = data["findings"]
    expected = c["first"]
    hits = []
    harmful = []
    pending = []
    minority_harm = []
    checks = []
    exact = []
    for i, f in enumerate(findings):
        target = 0 if expected == f["line"] else None
        rating = review(proposal(c, f), votes, target)
        checks.append(rating)
        if rating is None:
            pending.append(i)
            if votes and any(row[4] == "yes" for row in ballots_for(proposal(c, f), votes)):
                minority_harm.append(i)
        elif rating.harmful:
            harmful.append(i)
        elif rating.useful and target == 0:
            hits.append(i)
        if target == 0 and f["rule"] == c["rule"]:
            exact.append(i)
    trace = data.get("trace")
    withdrawal = trace[c["focus"] - 1]["withdrawn"].get(c["rule"], []) if trace else []
    later = c["resolution"]
    withdrawn_at_repair = bool(later and f"s{later}" in withdrawal)
    if c["uncertain"]:
        # The first-use location stays visible even if the guess itself is challenged.
        complete = None
    elif c["gap"]:
        complete = bool(hits and exact and set(hits) & set(exact) and not harmful)
        if pending and not harmful and not complete:
            complete = None
    else:
        complete = not findings
    return dict(
        hits=hits,
        harmful=harmful,
        pending=pending,
        minority_harm=minority_harm,
        checks=checks,
        exact=exact,
        withdrawn_at_repair=withdrawn_at_repair,
        complete=complete,
    )


def aggregate(cases, run, votes):
    key = {}
    raw = {}
    labels = {}
    metrics = Counter()
    times = []
    first = []
    reviewed_topics = set()
    confirmed = possible = 0
    for c in cases:
        case = c["case"]
        key[case] = [Mark(c["first"], c["rule"])] if c["gap"] else []
        data = run.get(case)
        if data is None:
            possible += int(c["gap"])
            continue
        times.append(data["seconds"])
        metrics["cost_upper_usd"] += sum(call.get("upper_usd", 0) for call in data["calls"])
        r = result(c, data, votes)
        if r is None:
            possible += int(c["gap"])
            raw[case] = {"error": True}
            continue
        findings = data["findings"]
        raw[case] = {"diagnostics": [dict(line=f["line"], rule_id=f["rule"]) for f in findings]}
        for i, rating in enumerate(r["checks"]):
            if rating is not None:
                labels[case, i] = rating
                reviewed_topics.add(c["topic"])
        metrics["minority_harm"] += len(r["minority_harm"])
        confirmed += int(bool(r["hits"]))
        possible += int(
            bool(r["hits"]) or any(findings[i]["line"] == c["first"] for i in r["pending"])
        )
        if r["hits"]:
            rank = r["hits"][0]
            first.append(rank + 1)
            metrics["prior_harm"] += sum(i < rank for i in r["harmful"])
        if c["gap"]:
            metrics["silent_misses"] += not findings
            metrics["detected_or_later_withdrawn"] += bool(r["exact"] or r["withdrawn_at_repair"])
        elif not c["uncertain"]:
            metrics["controls"] += 1
            metrics["alerts_on_controls"] += bool(findings)
            if c["role"]:
                metrics["expert_controls"] += 1
                metrics["expert_alerts"] += bool(findings)
        metrics["unknown_actions"] += len(r["pending"])
    summary = score(key, raw, labels)
    denominator = summary["all_marks"]
    incomplete = bool(summary["invalid"] or summary["missing"])
    n = (
        summary["useful_recall"]["numerator"]
        if summary["useful_recall"] and not incomplete
        else None
    )
    # Never present complete-case rates as a decision on an incomplete panel.
    if incomplete:
        summary["useful_recall"] = None
    return dict(
        summary=summary,
        recall_bounds=dict(lower_hits=confirmed, upper_hits=possible, opportunities=denominator),
        reviewed_topics=len(reviewed_topics),
        counts=dict(metrics),
        first_ranks=first,
        mean_latency_s=statistics.mean(times) if times else None,
        cost_upper_per_useful_hit=metrics["cost_upper_usd"] / n if n else None,
    )


def paired(deltas):
    if not deltas or any(len(v) < 4 for v in deltas.values()) or set(deltas) != {"en", "ru"}:
        return None
    rng = random.Random(438)
    values = deltas["en"] + deltas["ru"]
    draws = sorted(
        sum(sum(rng.choices(deltas[lang], k=len(deltas[lang]))) for lang in ("en", "ru"))
        / len(values)
        for _ in range(10000)
    )
    wins = sum(x > 0 for x in values)
    losses = sum(x < 0 for x in values)
    n = wins + losses
    p = min(1, 2 * sum(math.comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n)
    return dict(
        mean=statistics.mean(values),
        lo=draws[249],
        hi=draws[9749],
        wins=wins,
        ties=len(values) - n,
        losses=losses,
        sign_p=p,
    )


def compare(cases, runs, challenger, votes):
    deltas = defaultdict(list)
    for c in cases:
        if not c["primary"]:
            continue
        outcomes = []
        for arm in (challenger, "cli"):
            hits = []
            for k in range(3):
                r = result(c, runs[arm, k].get(c["case"]), votes)
                if r is None or r["pending"]:
                    return None
                hits.append(bool(r["hits"]))
            outcomes.append(statistics.mean(hits))
        deltas[c["lang"]].append(outcomes[0] - outcomes[1])
    return paired(deltas)


def report(folder, votes=None):
    verify("scoring.sha256")
    verify("first.sha256")
    verify("run.sha256")
    runs = defaultdict(dict)
    for _name, c, arm, k, data in records(folder):
        runs[arm, k][c["case"]] = data
    if not runs:
        raise ValueError("No results")
    out = {}
    for rule in ("LOD002", "LOD003"):
        cases = [c for c in readings() if c["rule"] == rule]
        subsets = {
            v: [c for c in cases if c["variant"] == v]
            for v in sorted({c["variant"] for c in cases})
        }
        subsets.update(
            {
                lang: [c for c in cases if c["lang"] == lang and not c["uncertain"]]
                for lang in ("en", "ru")
            }
        )
        subsets["sensitivity"] = [
            c for c in cases if c["topic"] not in ("03", "04") and not c["uncertain"]
        ]
        subsets["all"] = cases
        subsets["primary"] = [c for c in cases if c["primary"]]
        subsets["certain"] = [c for c in cases if not c["uncertain"]]
        out[rule] = {
            arm: {
                part: [aggregate(group, runs[arm, k], votes) for k in range(3)]
                for part, group in subsets.items()
            }
            for arm in ARMS
        }
        for arm in ARMS:
            passes = [runs[arm, k] for k in range(3)]
            out[rule][arm]["variation"] = {
                name: variation(out[rule][arm][name]) for name in subsets
            }
            out[rule][arm]["stability"] = stability(cases, passes)
            out[rule][arm]["groups"] = [groups(cases, run, votes, result) for run in passes]
        out[rule]["paired"] = {a: compare(cases, runs, a, votes) for a in ARMS[1:]}
    return out


if __name__ == "__main__":
    paths = {seed: HERE / f"ratings-{seed}.json" for seed in SEEDS}
    votes = None
    if any(path.exists() for path in paths.values()):
        votes = {
            seed: ratings(json.loads(path.read_text()), pack(HERE / "raw", seed))
            for seed, path in paths.items()
        }
    print(json.dumps(report(HERE / "raw", votes), indent=2))
