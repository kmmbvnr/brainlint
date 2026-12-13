"""Local outcomes only. No participant identifiers in report outputs."""

import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from statistics import mean

from predict441 import ARMS, HERE, PAIRS, inventory, verify


def rows(name):
    with (HERE / "raw" / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def features(s, n):
    words = re.findall("[a-zA-Z]+", s["sentence_text"])
    return [
        1,
        math.log(len(words)),
        int(s["sentence_index"]) / n,
        mean(map(len, words)),
        mean(len(w) >= 8 for w in words),
        int(s["variant"] == "simp"),
    ]


def observations():
    verify("data.sha256")
    docs = inventory()
    texts = {(d, r["sentence_index"]): r for d, rs in docs.items() for r in rs}
    background = {(x["worker_id"], x["doc_id"]): x for x in rows("document_ratings")}

    def build(r, indices):
        d, w = r["doc_id"], r["worker_id"]
        lines = [texts[d, str(int(float(i)))] for i in indices]
        x = [mean(vals) for vals in zip(*(features(s, len(docs[d])) for s in lines), strict=True)]
        return int(r["doc_pair_id"]), w, x, [s["sentence_uid"] for s in lines]

    out = defaultdict(list)
    for r in rows("annotations"):
        if r["doc_id"] not in docs or r["included_in_paper_sentence_analysis"] != "True":
            continue
        p, w, x, ids = build(r, [r["sentence_index"]])
        assert ids == [r["sentence_uid"]]
        b = background[w, r["doc_id"]]
        for task in ("perceived_understanding", "processing_ease", "background"):
            y = float(r["perceived_understanding" if task == "background" else task])
            extra = (
                [
                    float(b["topic_familiarity"]),
                    int("Academic or research articles" in b["academic_reading_background"]),
                ]
                if task == "background"
                else []
            )
            out[task].append((p, w, x + extra, ids, y))
    items = {q["mcq_id"]: q for q in rows("mcq_items")}
    missing = 0
    for r in rows("mcq_responses"):
        if r["doc_id"] not in docs or r["included_in_final_paper_analysis"] != "True":
            continue
        q = items[r["mcq_id"]]
        assert q["doc_pair_id"] == r["doc_pair_id"] and q["question"] == r["question_text"]
        orig = int(q["critical_evidence_orig_sentence_index"])
        indices = [orig]
        if r["variant"] == "simp":
            indices = sorted(
                set(map(int, json.loads(q["critical_evidence_simp_sentence_indices_json"])))
            )
            assert indices == [
                int(s["sentence_index"])
                for s in docs[r["doc_id"]]
                if s["mapped_orig_sentence_index"] == str(orig)
            ]
        if not indices:
            missing += 1
            continue
        data = (*build(r, indices), int(r["is_correct"] == "False"))
        out["error"].append(data)
        if len(indices) == 1:
            out["single"].append(data)
        if int(float(r["critical_evidence_sentence_index_this_variant"])) in indices:
            out["concordant"].append(data)
    print("Empty evidence sets excluded", missing)
    return out


def fit(data):
    n = len(data[0][0])
    m = [
        [sum(x[i] * x[j] for x, _ in data) + 1e-6 * (i == j and i > 0) for j in range(n)]
        + [sum(x[i] * y for x, y in data)]
        for i in range(n)
    ]
    for i in range(n):
        j = max(range(i, n), key=lambda k: abs(m[k][i]))
        m[i], m[j] = m[j], m[i]
        m[i] = [a / m[i][i] for a in m[i]]
        for j in range(n):
            if i != j:
                m[j] = [a - m[j][i] * b for a, b in zip(m[j], m[i], strict=True)]
    return [r[-1] for r in m]


def interval(diffs):
    rng = random.Random(441)
    workers = sorted({w for _, w in diffs})
    boot = []
    for _ in range(2000):
        ps = Counter(rng.choices(PAIRS, k=len(PAIRS)))
        ws = Counter(rng.choices(workers, k=len(workers)))
        total = n = 0
        for (p, w), values in diffs.items():
            weight = ps[p] * ws[w]
            total += weight * sum(values)
            n += weight * len(values)
        if n:
            boot.append(total / n)
    boot.sort()
    return boot[int(0.025 * len(boot))], boot[int(0.975 * len(boot)) - 1]


def run(data, flags):
    def vector(x, ids):
        return [*x, max(flags[i] for i in ids)]

    diffs = defaultdict(list)
    base = []
    for pair in PAIRS:
        test = [r for r in data if r[0] == pair]
        workers = {r[1] for r in test}
        train = [r for r in data if r[0] != pair and r[1] not in workers]
        b = fit([(x, y) for _, _, x, _, y in train])
        a = fit([(vector(x, ids), y) for _, _, x, ids, y in train])
        for p, w, x, ids, y in test:
            loss = (y - sum(i * j for i, j in zip(b, x, strict=True))) ** 2
            base.append(loss)
            diffs[p, w].append(
                loss - (y - sum(i * j for i, j in zip(a, vector(x, ids), strict=True))) ** 2
            )
    slope = fit([(vector(x, ids), y) for _, _, x, ids, y in data])[-1]
    gains = [sum(sum(v) for (p, _), v in diffs.items() if p == pair) for pair in PAIRS]
    return [
        len(data),
        len({r[1] for r in data}),
        mean(base),
        sum(gains) / len(data),
        *interval(diffs),
        slope,
        sum(v > 0 for v in gains),
        sum(v < 0 for v in gains),
    ]


def report():
    docs = inventory()
    records = [json.loads(line) for line in (HERE / "flags.jsonl").read_text().splitlines()]
    assert len(records) == 180 and len({(r["doc"], r["arm"], r["k"]) for r in records}) == 180
    for arm in ARMS:
        subset = [r for r in records if r["arm"] == arm]
        assert {(r["doc"], r["k"]) for r in subset} == {(d, k) for d in docs for k in range(3)}
        flags = Counter()
        for r in subset:
            for i in {i for i, label in r["flags"] if label in ("LOD002", "LOD003")}:
                flags[docs[r["doc"]][i - 1]["sentence_uid"]] += 1 / 3
        print(
            arm,
            "flagged at least once",
            len(flags),
            "failures",
            sum(bool(r["error"]) for r in subset),
        )
        for task, data in observations_cache.items():
            print(task, *[round(x, 5) for x in run(data, flags)])


if __name__ == "__main__":
    observations_cache = observations()
    report()
