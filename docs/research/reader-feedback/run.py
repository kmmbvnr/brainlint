"""Run the paired prefix study or reproduce it without network access."""

import argparse
import json
import time
from pathlib import Path

from scripts.measurement_extraction import Calls

PROMPT = """Simulate this particular reader at the highlighted sentence, using only the supplied
reader profile and text read through this point. When a reader ledger is supplied, consider its
entries fallible and verify the source and owner before applying them. Determine what this
sentence allows the reader to understand, decide or predict. Keep an observed fact separate
from a usable conditional rule. Knowing the words alone does not establish the relation.
A possibility, a guess, or a rule about another object is not a usable rule for the decision.
A question or observation can prepare a demonstration without yet needing its answer.
Use status blocked only at the first actual dependency the reader cannot make. Give a specific
author edit that would enable the next prediction without erasing the demonstration. Use status
ready for a justified decision, observe for preparation, question for an open question.
If a current statement supplies an earlier missing rule, link to the earlier blocked sentence;
its original gap remains. If it answers a previous explicit question, identify its sentence.
Report one principal text claim where appropriate and separately any usable relation actually
learned here, with its owner and condition. For every nonempty learning item give an exact
continuous quote from the current sentence. Separate uncertain conjectures from usable rules.
For ready or blocked specify the rule that is used or needed. For a blocked decision provide a
verbatim current target and a concrete edit in the passage language; otherwise leave edit empty.
Name an earlier source sentence used for the decision if applicable; use 0 for absent links.
Never infer a student's actual response. Use the passage language for all reader-facing text."""
STR = {"type": "string"}
INT = {"type": "integer"}
FIELDS = {
    "status": {"type": "string", "enum": ["blocked", "ready", "observe", "question"]},
    "claim": STR,
    "claim_quote": STR,
    "learned_relation": STR,
    "relation_owner": STR,
    "relation_quote": STR,
    "certainty": {"type": "string", "enum": ["supported", "uncertain", "none"]},
    "decision_relation": STR,
    "used_line": INT,
    "target": STR,
    "edit": STR,
    "repairs_line": INT,
    "answers_line": INT,
}
FORMAT = {
    "type": "json_schema",
    "strict": True,
    "name": "reader_step",
    "schema": {
        "type": "object",
        "properties": FIELDS,
        "required": list(FIELDS),
        "additionalProperties": False,
    },
}


def request(meter, profile, sentences, line, ledger):
    user = {
        "profile": profile,
        "prior_sentences": [[i, s] for i, s in enumerate(sentences[: line - 1], 1)],
        "current": [line, sentences[line - 1]],
    }
    if ledger is not None:
        user["reader_ledger"] = ledger
    start = time.monotonic()
    response = meter.create(
        model="gpt-6-luna",
        reasoning={"effort": "none"},
        store=False,
        service_tier="default",
        input=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        ],
        text={"format": FORMAT},
    )
    return json.loads(response.output_text), time.monotonic() - start


def transition(raw, source, line, ledger):
    events = ledger["events"]
    status = raw["status"]

    def located(quote):
        return bool(quote.strip()) and quote in source

    changes = []

    def add(kind, **details):
        changes.append(dict(kind=kind, line=line, **details))

    if raw["claim"].strip() and located(raw["claim_quote"]):
        add("claim", text=raw["claim"], quote=raw["claim_quote"])
    if (
        raw["learned_relation"].strip()
        and raw["relation_owner"].strip()
        and located(raw["relation_quote"])
    ):
        add(
            "usable_relation" if raw["certainty"] == "supported" else "tentative_relation",
            text=raw["learned_relation"],
            owner=raw["relation_owner"],
            quote=raw["relation_quote"],
        )
    if status == "question":
        add("question", quote=source)
    if (
        status == "blocked"
        and located(raw["target"])
        and raw["decision_relation"].strip()
        and raw["edit"].strip()
    ):
        add("blocked", text=raw["decision_relation"], quote=raw["target"], edit=raw["edit"])
    for old_kind, new_kind, ref in (
        ("blocked", "repair", raw["repairs_line"]),
        ("question", "answer", raw["answers_line"]),
    ):
        prior = any(e["kind"] == old_kind and e["line"] == ref for e in events)
        duplicate = any(e["kind"] == new_kind and e["earlier"] == ref for e in events)
        grounded = (
            any(e["kind"] == "usable_relation" for e in changes)
            if new_kind == "repair"
            else any(e["kind"] in ("claim", "usable_relation") for e in changes)
        )
        if prior and not duplicate and grounded:
            add(new_kind, earlier=ref, quote=source)
    events.extend(changes)
    return changes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    cases = json.loads(args.inputs.read_text())
    directory = args.directory
    directory.mkdir(exist_ok=True)
    meter = Calls(args.live, directory=directory, budget=0.10, max_calls=160)
    output = {}
    for k, c in cases.items():
        profile = {"prior": c["reader_prior"], "goal": c["goal"]}
        sentences = c["text"].splitlines()
        output[k] = {}
        for arm in ("prefix", "feedback"):
            ledger = {"initial_prior": profile, "events": []}
            trace = []
            output[k][arm] = trace
            for line, source in enumerate(sentences, 1):
                before = len(ledger["events"])
                try:
                    raw, elapsed = request(
                        meter, profile, sentences, line, ledger if arm == "feedback" else None
                    )
                    changes = transition(raw, source, line, ledger)
                    row = dict(
                        line=line, before_events=before, raw=raw, accepted=changes, seconds=elapsed
                    )
                except (ValueError, KeyError) as exc:
                    row = dict(
                        line=line, before_events=before, unavailable=type(exc).__name__, accepted=[]
                    )
                trace.append(row)
        print(k, flush=True)
        (directory / "trace.json").write_text(
            json.dumps(output, ensure_ascii=False, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
