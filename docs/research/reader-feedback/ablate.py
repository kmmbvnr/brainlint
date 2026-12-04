"""Supplemental single-event deletion, separate from the paired arms."""

import argparse
import json
from pathlib import Path

from run import request, transition

from scripts.measurement_extraction import Calls


def select(cases, traces):
    found = {}
    for key in cases:
        prior = []
        for con, feed in zip(traces[key]["prefix"], traces[key]["feedback"], strict=True):
            raw = feed.get("raw", {})
            prior_line = raw.get("used_line", 0) or raw.get("repairs_line", 0)
            ref = raw.get("repairs_line", 0)
            issue = any(e["kind"] == "repair" for e in feed["accepted"])
            changed = con.get("raw", {}).get("status") != raw.get("status") or [
                (e["kind"], e.get("edit"))
                for e in con["accepted"]
                if e["kind"] in ("repair", "blocked")
            ] != [
                (e["kind"], e.get("edit"))
                for e in feed["accepted"]
                if e["kind"] in ("repair", "blocked")
            ]
            for label, line in (("first_difference", prior_line), ("repair", ref)):
                if label in found or not (changed if label == "first_difference" else issue):
                    continue
                relevant = [e for e in prior if e["line"] == line]
                if not relevant:
                    # Only delete an identifiable premise, question or block, not an arbitrary fact.
                    relevant = [
                        e for e in prior if e["kind"] in ("usable_relation", "blocked", "question")
                    ]
                if relevant:
                    event = next(
                        (
                            e
                            for e in reversed(relevant)
                            if e["kind"]
                            in ("blocked", "usable_relation", "tentative_relation", "question")
                        ),
                        relevant[-1],
                    )
                    found[label] = (key, feed["line"], event, list(prior))
            prior.extend(feed["accepted"])
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    data = Path(__file__).parent
    cases = json.loads((data / "inputs.json").read_text())
    traces = json.loads((args.directory / "trace.json").read_text())
    meter = Calls(args.live, directory=args.directory, budget=0.10, max_calls=160)
    out = {}
    for label, (key, line, event, earlier) in select(cases, traces).items():
        c = cases[key]
        profile = {"prior": c["reader_prior"], "goal": c["goal"]}
        prior = list(earlier)
        prior.remove(event)
        ledger = dict(initial_prior=profile, events=prior)
        raw, seconds = request(meter, profile, c["text"].splitlines(), line, ledger)
        accepted = transition(raw, c["text"].splitlines()[line - 1], line, ledger)
        out[label] = dict(
            case=key, line=line, removed=event, raw=raw, accepted=accepted, seconds=seconds
        )
    (args.directory / "ablation.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
