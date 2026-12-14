"""Rebuild each ballot, including zero-result pages. No network needed."""

import gzip
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from statistics import mean

from astra422 import ARMS, DOCS, HERE, RAW, READERS, cli_case, encode, jobs, load, verify
from cli422a import production
from paste422 import extra
from probes422 import revised

ARCHIVE = HERE / "runs.json.gz"
METHODS = ARMS + "LDE"

# Reviewed boundaries of the primary location fields (zero-based output lines).
LOCATION = {
    "en1-A": [2, 26, 48],
    "en2-A": [2, 12, 29],
    "en3-A": [2, 12, 24],
    "ru1-A": [3, 16, 32],
    "ru2-A": [3, 16],
    "ru3-A": [2, 12, 29],
    "en2-B": [0],
    "en3-B": [0],
    "en1-C": [3, 10, 17, 24],
    "en2-C": [1, 10, 19, 28, 37, 46, 55],
    "en3-C": [2, 14],
    "ru1-C": [4, 16, 28],
    "ru2-C": [4, 18, 28],
    "ru3-C": [4, 14, 24, 38],
}


def split(k, a, d):
    if a == "L":
        return [(str(x["line"]) + " " + x["reason"] + " " + x["edit"], None) for x in d["findings"]]
    s = d["output"]
    if a in "PQDE":
        return [
            (f"{x.get('line', '')} {x['quote']} — {x['reason']} {x['action']}", x["quote"])
            for x in json.loads(s)
        ]
    if s == "No blocking issues found.":
        return []
    parts = re.split(r"(?m)^##+ \d+\. ", s)[1:] if a != "B" else [s]
    out = []
    for seg, i in zip(parts, LOCATION[k + "-" + a], strict=True):
        line = s.splitlines()[i]
        quotes = re.findall("[“«](.*?)[”»]", line)
        q = quotes[-1] if quotes else re.findall(r"`([^`]+)`", line)[-1]
        assert q in seg, (k, a, q)
        out.append((re.sub(r"\[[A-Z]{3}\d{3}\]", "", seg.strip()).replace("**", ""), q))
    return out


def identifier(r, k, a, i):
    return hashlib.sha256(encode([r, k, a, i]).encode()).hexdigest()[:9]


def ballot(rows, r, k):
    items = {identifier(r, k, a, i): s for a in METHODS for i, (s, _) in enumerate(rows[k, a])}
    assert len(items) == sum(len(rows[k, a]) for a in METHODS)
    return dict(sorted(items.items()))


def archive():
    data = {
        n: load(RAW / (n + ".json"))
        for n in [t[0] for t in jobs() + extra() + revised()] + [k + "-L" for k in DOCS]
    }
    ARCHIVE.write_bytes(gzip.compress(encode(data).encode(), mtime=0))


def audit():
    verify()
    for row in (HERE / "supplement.sha256").read_text().splitlines():
        h, p = row.split()
        assert hashlib.sha256((HERE / p).read_bytes()).hexdigest() == h, p
    data = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    costs = {}
    for n, q, limit in jobs() + extra() + revised():
        d = data[n]
        assert d["model"] == "gpt-6-astra" and d["status"] == "completed"
        assert d["params"] == dict(
            model=d["model"],
            input=q,
            store=False,
            max_output_tokens=limit,
            reasoning=dict(effort="low"),
        )
        u = d["usage"]
        usd = (
            u["input_tokens"]
            + 5 * u["output_tokens"]
            + 0.25 * (u["input_tokens_details"].get("cache_write_tokens") or 0)
        ) / 1e5
        assert abs(usd - d["usd"]) < 1e-8
        costs[n] = usd
    assert sum(costs.values()) <= 18
    for k in DOCS:
        n = k + "-L"
        d = data[n]
        with tempfile.TemporaryDirectory() as tmp:
            replay = production(None, cli_case(k), Path(tmp), replay=d["recording"])
        assert d["findings"] == replay["findings"] and d["trace"] == replay["trace"]
        for t in d["calls"]:
            assert t["model"] == "gpt-6-luna"
            amount = (t["input"] + 5 * t["output"] + 0.25 * t["written"]) / 1e7
            assert abs(amount - t["upper_usd"]) < 1e-9
        costs[n] = sum(t["upper_usd"] for t in d["calls"])
    assert sum(costs[k + "-L"] for k in DOCS) <= 5
    rows = {(k, a): split(k, a, data[k + "-" + a]) for k in DOCS for a in METHODS}
    return rows, costs


def mask(rows):
    for r in READERS:
        for k in DOCS:
            (RAW / f"{r}-{k}.json").write_text(encode(ballot(rows, r, k)))


def report(rows, costs):
    marks = {r: load(HERE / f"first{r}.json") for r in READERS}
    ratings = {r: load(HERE / f"votes{r}.json") for r in READERS}
    table = [
        "| Arm | Comments | Useful | Harm | Useful disagreement | Harm disagreement | "
        "Exact quote | Unique exact | Match recall | Useful recall | USD |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    doc = {}
    thirds = {}
    for k in DOCS:
        for r in READERS:
            assert ratings[r][k].keys() == ballot(rows, r, k).keys()
    for a in METHODS:
        thirds[a] = [[0, 0] for _ in range(3)]
        total = use = harm = du = dh = exact = unique = 0
        for k, text in DOCS.items():
            observed = {r: set() for r in READERS}
            helpful = {r: set() for r in READERS}
            for i, (_, q) in enumerate(rows[k, a]):
                total += 1
                exact += bool(q and q in text)
                unique += bool(q and text.count(q) == 1)
                pair = [ratings[r][k][identifier(r, k, a, i)] for r in READERS]
                good = all(v == "Y" for _, v in pair)
                use += good
                harm += all(v == "H" for _, v in pair)
                du += sum(v == "Y" for _, v in pair) == 1
                dh += sum(v == "H" for _, v in pair) == 1
                for r, (n, v) in zip(READERS, pair, strict=True):
                    assert v in ("Y", "N", "H") and type(n) is int and 0 <= n <= len(marks[r][k])
                    if n:
                        observed[r].add(n)
                        if good:
                            helpful[r].add(n)
            for r in READERS:
                for j, (number, _, _) in enumerate(marks[r][k], 1):
                    zone = 3 * (number - 1) // len(text.splitlines())
                    thirds[a][zone][0] += int(j in helpful[r])
                    thirds[a][zone][1] += 1
            doc[k, a] = [
                mean(len(pool[r]) / (len(marks[r][k]) or 1) for r in READERS)
                for pool in (observed, helpful)
            ]
        recall, utility = (mean(doc[k, a][i] for k in DOCS) for i in (0, 1))
        cost = sum(costs[k + "-" + a] for k in DOCS)
        table.append(
            f"| {a} | {total} | {use} ({use / total:.1%}) | {harm} | {du} | {dh} | "
            f"{exact if a != 'L' else '—'} | {unique if a != 'L' else '—'} | "
            f"{recall:.1%} | {utility:.1%} | {cost:.4f} |"
        )
    table += [
        "",
        "## Useful recall by guide",
        "",
        "| Guide | P | Q | A | B | C | L | D | E |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k in DOCS:
        table.append("| " + k + " | " + " | ".join(f"{doc[k, a][1]:.1%}" for a in METHODS) + " |")
    table += [
        "",
        "## Exploratory pooled hits by third of physical lines",
        "",
        "Each reader mark counts separately. Shared marks can occur twice.",
        "",
        "| Arm | Early | Middle | Late |",
        "|---|---:|---:|---:|",
    ]
    for a in METHODS:
        table.append("| " + a + " | " + " | ".join(f"{n}/{m}" for n, m in thirds[a]) + " |")
    table += ["", f"Total including short controls USD {sum(costs.values()):.6f}."]
    return "\n".join(table) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--pack"]:
        archive()
    rows, costs = audit()
    if sys.argv[1:] == ["--pack"]:
        mask(rows)
    else:
        print(report(rows, costs), end="")
