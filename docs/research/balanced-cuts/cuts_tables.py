"""Tables from all original jobs and independently masked review votes."""

import statistics
from collections import Counter

from compare_cuts import ARMS, HERE
from cut_scores import load, measure, summarize


def frac(n, d):
    return f"{n}/{d}" if d else "—"


def table(title, columns, rows):
    print(f"\n### {title}\n")
    print("| " + " | ".join(columns.split("/")) + " |")
    print("|" + "---|" * len(columns.split("/")))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")


def render(folder):
    entries = list(load(folder))
    scores = summarize(entries)
    print("# Paired deletion and shortening results")
    print("""
Three repetitions of the same eight topics. Advice includes two profiles.
Single removal and shortening use the first-time reader. Slices overlap.
Precision below excludes unresolved reference labels. Unknown cuts are
shown separately. Counts of cuts refer to distinct sentence positions per
reading. Editorial review counts every proposal in delivery order.
A dash means no eligible denominator.""")
    for task in ("advice", "isolated"):
        rows = []
        for arm in ARMS:
            for slice_ in (
                ["all", "en", "ru", "role0", "role1"] if task == "advice" else ["all", "en", "ru"]
            ):
                r = Counter(scores[f"{task}|{arm}|{slice_}"])
                rows.append(
                    [
                        arm,
                        slice_,
                        frac(r["cut_S"], r["cut_S"] + r["cut_P"]),
                        frac(r["cut_S"], r["S"]),
                        frac(r["cut_P"], r["P"]),
                        frac(r["cut_U"], r["U"]),
                        r["emitted"],
                    ]
                )
        table(
            task.capitalize() + " by original label",
            "Arm/Slice/Safe precision/Safe recall/Protected cut/Unresolved cut/Emitted",
            rows,
        )
    rows = []
    for task in ("advice", "isolated"):
        for arm in ARMS:
            p = scores[f"{task}|{arm}|pairs"]
            rows.append([task, arm, p["eligible"], p["both"], p["missed"], p["unsafe"]])
    table(
        "Paired focal decisions", "Task/Arm/Eligible/Both correct/Missed safe/Cut necessary", rows
    )
    rows = []
    for arm in ARMS:
        for slice_ in ("all", "run0", "run1", "run2"):
            v = Counter(scores[f"advice|{arm}|{slice_}"])
            rows.append(
                [
                    arm,
                    slice_,
                    v["emitted"],
                    v["silent"],
                    v["useful"],
                    v["other"],
                    v["unknown"],
                    v["harm"],
                    v["dissent_harm"],
                    round(v["first_rank"] / v["has_useful"], 2) if v["has_useful"] else "—",
                    v["prior_harm"],
                ]
            )
    table(
        "Advice after applying each edit",
        "Arm/Slice/Proposals/Silent readings/Useful/Other/Unresolved/"
        "Harm/Minority harm/Mean first useful rank/Prior harm",
        rows,
    )
    rows = []
    for arm in ARMS:
        for slice_ in ("all", "en", "ru", "matched"):
            r = Counter(scores.get(f"shorten|{arm}|{slice_}", {}))
            rows.append(
                [
                    arm,
                    slice_,
                    r["jobs"],
                    r["invalid"],
                    round(r["reduction"] / (r["jobs"] - r["invalid"]), 1)
                    if r["jobs"] > r["invalid"]
                    else "—",
                    r["in_range"],
                    r["empty"],
                    r["unchanged"],
                    r["success"],
                    r["possible"],
                    frac(r["answers"], 2 * r["jobs"]),
                    r["motivation_N"],
                    r["facts_N"],
                    r["lost_purpose_despite_answers"],
                    r["harm_Y"],
                    r["harm_U"],
                ]
            )
    table(
        "Whole output",
        "Arm/Slice/Docs/Invalid/Mean reduction %/In range/Empty/Unchanged/Pass/"
        "Upper pass/Answers/Lost purpose/Factual loss/"
        "Lost purpose despite answers/Harm/Disputed harm",
        rows,
    )
    rows = []
    table(
        "Second copy in eligible advice pairs",
        "Arm/Safe cuts/Protected kept",
        [
            [arm, frac(v["cut_S"], v["S"]), frac(v["P"] - v["cut_P"], v["P"])]
            for arm in ARMS
            for v in [scores[f"advice|{arm}|second"]]
        ],
    )
    table(
        "Exploratory sensitivities",
        "Arm/Repeat position/Eligible/Focal hit/Either safe hit",
        [
            [arm, order, v["eligible"], v["focal"], v["either"]]
            for arm in ARMS
            for order in ("visible", "later")
            for v in [scores[f"advice|{arm}|{order}"]]
        ],
    )
    table(
        "Ignoring length",
        "Arm/Usable/Unresolved/All",
        [
            [arm, v["usable"], v["uncertain"], v["jobs"]]
            for arm in ARMS
            for v in [scores[f"shorten|{arm}|all"]]
        ],
    )
    for task in ("advice", "shorten", "either", "unrestricted"):
        for arm in ARMS[1:]:
            for i, label in enumerate(("lower", "upper")):
                d = scores[f"{task}|{arm}|paired{i}"]
                if d is not None:
                    rows.append(
                        [
                            task,
                            arm,
                            label,
                            d["topics"],
                            round(100 * d["mean"], 1),
                            f"{100 * d['lo']:.1f} to {100 * d['hi']:.1f}",
                            f"{d['wins']}/{d['ties']}/{d['losses']}",
                            d["sign_p"],
                            d["minimum_met"],
                        ]
                    )
    table(
        "Paired gain over CLI in percentage points",
        "Task/Arm/Scenario/Topics/Mean/95% interval/W–T–L/Sign p/Minimum met",
        rows,
    )
    rows = []
    for task in ("advice", "isolated", "shorten"):
        for arm in ARMS:
            r = Counter(scores[f"{task}|{arm}|all"])
            runs = [Counter(scores[f"{task}|{arm}|run{k}"]) for k in range(3)]
            field = {"advice": "useful", "isolated": "cut_S", "shorten": "success"}[task]
            counts = [v[field] for v in runs]
            rows.append(
                [
                    task,
                    arm,
                    r["jobs"],
                    ", ".join(map(str, counts)),
                    f"{statistics.stdev(counts):.2f}",
                    f"{r['seconds'] / r['jobs']:.2f}",
                    f"{r['usd']:.4f}",
                    f"{r['usd'] / r[field]:.4f}" if r[field] else "—",
                ]
            )
    table(
        "Counts per pass and resources",
        "Task/Arm/Jobs/Success counts/SD/Mean seconds/USD upper/USD per success",
        rows,
    )
    print("""
Invalid rewrites count as failed documents and preserve zero answers.
They have no measured length or editorial ballot.
The matched slice requires all three reductions in range and no more than
five percentage points apart within the same reading and run. Upper pass
includes unresolved in-range outcomes. Confirmed motivation loss includes
missing framing even if both factual answers survive. Harm denotes agreement
of both judges. Paired bounds assign disputes against and then in favor of
the challenger. Intervals condition on each assignment. Each original
topic is resampled with its versions and runs. Advice comparisons use only
the focal safe sentence for first-time readers. Exploratory "either"
also allows the changed line when agreed safe and useful, requiring
the protected focal line to survive in the original. Visible means
the changed line precedes the focal one. "Unrestricted" drops length. Small subsamples below the
minimum are descriptive. Success counts for resources are useful proposals,
safe individual cuts and usable whole documents respectively.""")
    table(
        "Reduction (%) in each parallel task",
        "Case/Run/" + "/".join(ARMS),
        [
            [case, k + 1, *[round(v[arm], 1) if v[arm] is not None else "invalid" for arm in ARMS]]
            for (case, k), v in reductions(entries).items()
        ],
    )


def reductions(entries):
    out = {}
    for e in entries:
        if e["task"] == "shorten":
            out.setdefault((e["c"]["case"], e["k"]), {})[e["arm"]] = measure(e).get("reduction")
    return out


if __name__ == "__main__":
    render(HERE / "raw")
