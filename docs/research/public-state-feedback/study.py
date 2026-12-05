"""Public #331 two-step test. Frozen request builders are imported from #265."""

import argparse
import hashlib
import json
import os
from pathlib import Path

from decisions import RULES, apply_updates, request, validate_advice
from meter import Meter

ROOT = Path(__file__).resolve().parent
PUBLIC = "fe151a123e1733f81768bc1b316e9f9460ae19eec82507af08410e71909d6cb2"
RULE_IDS = [key for key in RULES if key != "RED002"]


def encoded(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()


def digest(obj):
    return hashlib.sha256(encoded(obj)).hexdigest()


def run(inputs, replies, live):
    cases = json.loads(inputs.read_bytes())
    assert hashlib.sha256(inputs.read_bytes()).hexdigest() == PUBLIC
    assert os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") == (
        "https://api.openai.com/v1"
    )
    meter = Meter("/private/tmp/bl265-public-goldens", "golden") if live else None
    traces = {}
    hashes = {}
    reserved = 0
    for case, source in sorted(cases.items()):
        reader = {"language": source["lang"], "stereotype": source["profile"]}
        first = {"id": "s1", "text": source["history"]}
        target = {"id": "s2", "text": source["target"]}
        state = {}
        trace = {}
        for label in ["history", "empty", "acquired"]:
            prefix = [] if label == "history" else [first]
            current = first if label == "history" else target
            wire = state if label == "acquired" else {}
            params = request(
                "D", reader, prefix, current, {}, {}, wire, RULE_IDS, label != "history"
            )
            key = digest(params)
            hashes[f"{case}/{label}"] = key
            if key not in replies:
                if not live:
                    continue
                reserved += ((len(encoded(params)) + 1024) * 0.1 + 900 * 0.5) / 1e6
                assert len(replies) < 60 and reserved < 0.04
                try:
                    response = meter.call("331-public", params)
                except Exception as exc:
                    if type(exc).__name__ == "BudgetStop":
                        raise
                    replies[key] = {"failure": type(exc).__name__}
                else:
                    try:
                        replies[key] = json.loads(response.output_text)
                    except ValueError:
                        replies[key] = {"failure": "unparseable"}
                (ROOT / "replies.json").write_text(json.dumps(replies, ensure_ascii=False))
            result = replies[key]
            error = result.get("failure")
            if not error:
                error = validate_advice(result, current, prefix, RULE_IDS, {})
            row = {"digest": key, "accepted_before": wire, "error": error}
            if label == "history":
                updates = [{**u, "sentence": "s1"} for u in result.get("updates", [])]
                state, row["rejected"] = apply_updates({}, first, updates)
            row["advice"] = (
                {"unavailable": error}
                if error
                else {k: result[k] for k in ("rule", "quote", "reason", "edit")}
            )
            trace[label] = row
        traces[case] = trace
    return traces, hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    saved = ROOT / "replies.json"
    if args.live and saved.exists():
        raise ValueError("no live restart")
    data = json.loads(saved.read_bytes()) if saved.exists() else {}
    traces, hashes = run(args.inputs, data, args.live)
    args.output.write_bytes(encoded({"traces": traces, "hashes": hashes}))
