"""Mask full panels once, archive records, and estimate the cost of conditional execution."""

import argparse
import gzip
import json
import random
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def card(reading, arm):
    edits = []
    unavailable = []
    if arm == "cli":
        report = reading["cli"]
        if report["status"] == "complete":
            edits = [{"line": d["line"], "advice": d["message"]} for d in report["diagnostics"]]
        else:
            unavailable = [row["line"] for row in reading["rows"]]
    else:
        for row in reading["rows"]:
            if arm == "gated" and not row["pass"]:
                continue
            value = row["warrant"]
            if value["status"] != "complete":
                unavailable.append(row["line"])
            elif value["response"]["action"] != "none":
                d = value["response"]
                edits.append({"line": row["line"], "advice": d["reason"] + " " + d["edit"]})
    return {"edits": edits, "unavailable": unavailable}


def pack(source, run, dest):
    data = {
        "sources": {},
        "cases": {},
        "retro": {},
        "ledger": read(run / "ledger.json"),
        "manifest": read(source / "manifest.json"),
    }
    cards = {}
    map_file = run / "mapping.json"
    mapping = read(map_file) if map_file.exists() else {}
    trace = {}
    for config in sorted(source.glob("*.yaml")):
        key = config.stem
        stem = key.rsplit("-", 1)[0]
        data["sources"][stem] = (source / (stem + ".txt")).read_text()
        native = read(run / f"cli-{key}.json")
        if native["status"] == "complete":
            response = native["response"]
            native = {
                "status": "complete",
                "diagnostics": [
                    {k: d[k] for k in ("line", "column", "rule_id", "message")}
                    for d in response["diagnostics"]
                ],
                "usage": response["texts"][0]["summary"]["llm"],
            }
        reading = {
            "cli": native,
            "rows": read(run / f"fresh-{key}.json"),
            "config": config.read_text(),
            "record": read(run / f"record-{key}.json") | {"source": stem + ".txt"},
        }
        data["cases"][key] = reading
        if key not in mapping:
            arms = ["cli", "warrant", "gated"]
            random.SystemRandom().shuffle(arms)
            mapping[key] = {label: a for label, a in zip("ABC", arms, strict=True)}
        trace[stem] = [{k: row[k] for k in ("line", "gate", "pass")} for row in reading["rows"]]
        cards[key] = {label: card(reading, a) for label, a in mapping[key].items()}
    for path in sorted(run.glob("retro-*.json")):
        data["retro"][path.stem.removeprefix("retro-")] = read(path)
    data["mapping"] = mapping
    (run / "qa").mkdir(exist_ok=True)
    (run / "qa" / "cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n")
    (run / "qa" / "gate-trace.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2) + "\n"
    )
    (run / "mapping.json").write_text(json.dumps(mapping, indent=2) + "\n")
    dest.write_bytes(gzip.compress(json.dumps(data, ensure_ascii=False).encode(), mtime=0))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for arg in ("source", "run", "dest"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    pack(a.source, a.run, a.dest)
