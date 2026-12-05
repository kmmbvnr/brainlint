"""Build a portable research ledger from the run files and the released QA inputs."""

import argparse
import gzip
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def main(run, inputs, output):
    data = {
        "provenance": read(inputs / "manifest.json"),
        "sources": {},
        "readings": {},
        "calls": read(run / "ledger.json"),
        "assignment": read(run / "mapping.json"),
    }
    for key, pair in read(run / "manifest.json").items():
        stem = Path(pair["text"]).stem
        text = (inputs / f"{stem}.txt").read_text()
        data["sources"][stem] = text
        record = read(run / f"{key}-record.json")
        cli = read(run / f"{key}-cli.json")
        if cli["status"] == "complete":
            # Preserve native order, wording, locations and usage; drop local path and summaries.
            cli = {
                "status": "complete",
                "diagnostics": [
                    {k: d[k] for k in ("rule_id", "message", "line", "column")}
                    for d in cli["response"]["diagnostics"]
                ],
                "usage": cli["response"]["texts"][0]["summary"]["llm"],
            }
        reading = {
            "config": (inputs / f"{key}.yaml").read_text(),
            "cli": cli,
            "record": record | {"source": stem + ".txt"},
        }
        for arm in ("warrant", "triplets"):
            reading[arm] = {
                i: read(run / f"{key}-{arm}-{i}.json")
                for i, line in enumerate(text.splitlines(), 1)
                if line.strip()
            }
        data["readings"][key] = reading
    output.write_bytes(
        gzip.compress(json.dumps(data, ensure_ascii=False, sort_keys=True).encode(), mtime=0)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("run", "inputs", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    main(args.run, args.inputs, args.output)
