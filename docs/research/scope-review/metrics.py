"""Summarize private run artifacts without publishing passage or response text."""

import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(run):
    manifest = json.loads((run / "baseline-manifest.json").read_text())
    ledger = json.loads((run / "ledger.json").read_text())
    readings = {}
    for case, paths in sorted(manifest.items()):
        reading = {k + "_sha256": digest(Path(paths[k])) for k in ("text", "config")}
        for arm in ("baseline", "candidate", "astra"):
            key = ("candidate-" if arm == "candidate" else "") + case
            engine = "astra" if arm == "astra" else "brainlint"
            model = "gpt-6-astra" if arm == "astra" else "gpt-6-luna"
            path = run / f"{key}-{engine}.json"
            native = json.loads(path.read_text())
            calls = [r for r in ledger if r["case"] == key and r["model"] == model]
            row = {
                "native_sha256": digest(path),
                "status": native["status"],
                "seconds": native.get("seconds"),
                "calls": len(calls),
                **{
                    k: sum(r.get(k, 0) for r in calls) for k in ("usd", "input", "cached", "output")
                },
            }
            if engine == "brainlint" and native["status"] == "complete":
                report = native["response"]
                diagnostics = report["diagnostics"]
                row["findings"] = [[d["line"], d["rule_id"]] for d in diagnostics]
                row["diagnostics_sha256"] = hashlib.sha256(
                    json.dumps(diagnostics, sort_keys=True).encode()
                ).hexdigest()
                row["recording_sha256"] = digest(run / f"{key}-record.json")
                row["cache_hits"] = report["texts"][0]["summary"]["llm"]["cache_hits"]
            reading[arm] = row
        readings[case] = reading
    return readings


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.directory), indent=2))
