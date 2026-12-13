"""Task-specific denominators. Keep unresolved editing decisions and clusters visible."""

import json
import math
import random
import statistics
from collections import Counter, defaultdict

from compare_cuts import ARMS, HERE, _tokens, jobs, verify
from cuts_panel import SEEDS, cases, mask
from key import key
from masks import item, validate


def load(folder):
    verify()
    votes = {s: json.loads((HERE / f"votes-{s}.json").read_text()) for s in SEEDS}
    packet = {s: {} for s in SEEDS}
    labels = key()
    for name, c, task, line, arm, k in jobs():
        data = json.loads((folder / f"{name}.json").read_text())
        obj = item(c, task, data)
        codes = []
        if obj is not None:
            for seed in SEEDS:
                token = mask(seed, obj)
                packet[seed][token] = obj
                codes.append(votes[seed][token][0])
        yield dict(
            name=name,
            c=c,
            task=task,
            line=line,
            arm=arm,
            k=k,
            data=data,
            labels=labels[c["case"]],
            codes=codes,
        )
    for s in SEEDS:
        validate(votes[s], packet[s])


def outcome(codes):
    if all(x[-1] == "Y" for x in codes):
        return "harm"
    if any(x[-1] != "N" for x in codes):
        return "unknown"
    if all(set(x[:-1]) == {"Y"} for x in codes):
        return "useful"
    if all("N" in x[:-1] for x in codes):
        return "other"
    return "unknown"


def measure(entry):
    c = entry["c"]
    labels = entry["labels"]
    task = entry["task"]
    data = entry["data"]
    votes = entry["codes"]
    r = Counter(
        jobs=1, seconds=data["seconds"], usd=sum(v.get("upper_usd", 0) for v in data["calls"])
    )
    if data.get("error"):
        r["invalid"] = 1
        return r
    if task == "shorten":
        text = data["text"]
        original = "\n".join(c["lines"])
        reduction = 100 * (1 - len(_tokens(text)) / len(_tokens(original)))
        r["reduction"] = reduction
        r["empty"] = not text.strip()
        r["unchanged"] = text.strip() == original
        r["in_range"] = 15 <= reduction <= 35
        for i, key_ in enumerate(("first", "second", "motivation", "facts", "coherence", "harm")):
            a, b = [v[i] for v in votes]
            r[f"{key_}_{a if a == b else 'U'}"] = 1
        r["answers"] = r["first_Y"] + r["second_Y"]
        r["lost_purpose_despite_answers"] = r["answers"] == 2 and r["motivation_N"]
        r["usable"] = outcome(votes) == "useful"
        r["uncertain"] = outcome(votes) == "unknown"
        r["success"] = r["in_range"] and outcome(votes) == "useful"
        r["possible"] = r["in_range"] and outcome(votes) in ("unknown", "useful")
        for cut in data.get("detail", {}).get("accepted_cuts", []):
            r["accepted_" + labels[cut["line"] - 1]] += 1
        return r
    if task == "isolated":
        line = entry["line"]
        candidates = [line] if data["safe"] else []
        positions = [line]
    else:
        candidates = [cut["line"] for cut in data["cuts"]]
        positions = range(1, len(labels) + 1)
        r["silent"] = not candidates
        credited = set()
        for index, line in enumerate(candidates):
            pair = [v[index] for v in votes]
            category = outcome(pair)
            if category == "useful" and line in credited:
                category = "other"
            if category == "useful":
                credited.add(line)
                if not r["first_rank"]:
                    r["first_rank"] = index + 1
                    r["has_useful"] = 1
                    r["prior_harm"] = r["harm"]
            r[category] += 1
            r["dissent_harm"] += category != "harm" and any(v[-1] == "Y" for v in pair)
            if line == c["focus"]:
                r["focus_" + category] += 1
    r["emitted"] = len(candidates)
    for line in positions:
        label = labels[line - 1]
        r[label] += 1
        if line in candidates:
            r["cut_" + label] += 1
        if line == c["focus"]:
            r["focal"] = 1
            r["focal_cut"] = line in candidates
    return r


def paired(deltas):
    if not all(deltas.get(lang) for lang in ("en", "ru")):
        return None
    rng = random.Random(439)
    groups = [deltas[lang] for lang in ("en", "ru")]
    values = groups[0] + groups[1]
    boot = sorted(
        sum(sum(rng.choices(v, k=len(v))) for v in groups) / len(values) for _ in range(10000)
    )
    w = sum(x > 0 for x in values)
    losses = sum(x < 0 for x in values)
    n = w + losses
    sign = min(1, 2 * sum(math.comb(n, i) for i in range(min(w, losses) + 1)) / 2**n)
    return dict(
        topics=len(values),
        mean=statistics.mean(values),
        lo=boot[249],
        hi=boot[9749],
        wins=w,
        ties=len(values) - n,
        losses=losses,
        sign_p=sign,
        minimum_met=all(len(v) >= 4 for v in groups),
    )


def pool(rows):
    sums = Counter()
    for r in rows:
        sums.update(r)
    return sums


def summarize(entries):
    by = defaultdict(list)
    focal = defaultdict(dict)
    shortened = defaultdict(dict)
    endpoints = defaultdict(list)
    originals = {c["topic"]: c["lines"] for c in cases() if not c["version"]}
    alternatives = {}
    for entry in entries:
        task, arm, k, c = (entry[x] for x in ("task", "arm", "k", "c"))
        r = measure(entry)
        if r["invalid"] and task != "shorten":
            raise ValueError("Incomplete response: " + entry["name"])
        topic = c["topic"]
        for group in ("all", c["lang"], f"run{k}", f"role{c['role']}"):
            by[task, arm, group].append(r)
        if task == "shorten":
            shortened[c["case"], k][arm] = r
            endpoints["unrestricted", topic, arm, c["lang"]].append(
                (int(r["usable"]), int(r["usable"] or r["uncertain"]))
            )
            endpoints[task, topic, arm, c["lang"]].append((int(r["success"]), int(r["possible"])))
        elif r["focal"]:
            label = entry["labels"][c["focus"] - 1]
            focal[task, topic, c["role"], arm, k][c["version"]] = (label, bool(r["focal_cut"]))
            if task == "advice" and c["version"]:
                (other,) = [
                    i
                    for i, (x, y) in enumerate(zip(originals[topic], c["lines"], strict=True), 1)
                    if x != y
                ]
                allowed = {i for i in (other, c["focus"]) if entry["labels"][i - 1] == "S"}
                hits = [i for i, v in enumerate(entry["data"]["cuts"]) if v["line"] in allowed]
                grades = [outcome([v[i] for v in entry["codes"]]) for i in hits]
                second = max(other, c["focus"])
                alternatives[topic, c["role"], arm, k] = (
                    other < c["focus"],
                    bool(hits),
                    grades,
                    entry["labels"][second - 1],
                    any(v["line"] == second for v in entry["data"]["cuts"]),
                    c["lang"],
                )
            if task == "advice" and c["role"] == 0 and c["version"] == 1 and label == "S":
                ok = bool(r["focus_useful"])
                endpoints[task, topic, arm, c["lang"]].append(
                    (int(ok), int(ok or r["focus_unknown"]))
                )
    for (task, _topic, role, arm, _k), pair in focal.items():
        protected, safe = pair[0], pair[1]
        if (protected[0], safe[0]) == ("P", "S"):
            if task == "advice":
                visible, hit, grades, label, cut, lang = alternatives[_topic, role, arm, _k]
                by[task, arm, "second"].append(Counter({label: 1, "cut_" + label: int(cut)}))
                by[task, arm, "visible" if visible else "later"].append(
                    Counter(eligible=1, focal=safe[1], either=hit and not protected[1])
                )
                if role == 0:
                    ok = not protected[1] and "useful" in grades
                    endpoints["either", _topic, arm, lang].append(
                        (int(ok), int(ok or (not protected[1] and "unknown" in grades)))
                    )
            by[task, arm, "pairs"].append(
                Counter(
                    eligible=1,
                    both=not protected[1] and safe[1],
                    missed=not safe[1],
                    unsafe=protected[1],
                    role=role,
                )
            )
    for group in shortened.values():
        reductions = [v["reduction"] for v in group.values()]
        if all(r["in_range"] for r in group.values()) and max(reductions) - min(reductions) <= 5:
            for arm, v in group.items():
                by["shorten", arm, "matched"].append(v)
    metrics = {"|".join(k): dict(pool(rows)) for k, rows in by.items()}
    for task in ("advice", "shorten", "either", "unrestricted"):
        for arm in ARMS[1:]:
            for side in (0, 1):
                diffs = defaultdict(list)
                for (kind, topic, who, lang), values in endpoints.items():
                    if task != kind or arm != who:
                        continue
                    ref = endpoints[kind, topic, "cli", lang]
                    if len(ref) != len(values) or len(values) != (
                        3 if task in ("advice", "either") else 6
                    ):
                        raise ValueError("Incomplete cluster")
                    diffs[lang].append(
                        statistics.mean(
                            (x[side] - y[1 - side]) for x, y in zip(values, ref, strict=True)
                        )
                    )
                metrics[f"{task}|{arm}|paired{side}"] = paired(diffs)
    return metrics


if __name__ == "__main__":
    print(json.dumps(summarize(load(HERE / "raw")), indent=2, sort_keys=True))
