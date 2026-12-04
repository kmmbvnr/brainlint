"""Replay the prefix-only reader transition study (#111)."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from brainlint.config import load_config
from brainlint.goals import MODEL, DecisionsBackend, request_key
from brainlint.llm import ResponseCache
from scripts.reader_selection import DATA, RECORDS
from scripts.record_decisions import decision_cost

REPLIES = DATA / "transition-responses.jsonl"
INSTRUCTIONS = {
    "bridge": "Does the given evidence establish the requested premise for this particular case? "
    "Demand a stated or entailed connection. Mere compatibility or shared topic is insufficient.",
    "revision": "Does the new evidence qualify, contradict, or narrow the interpretation of "
    "the earlier result? An unrelated detail or a plan for future work is insufficient.",
}


class SemanticGate:
    def __init__(self, live, scratch):
        self.live = live
        self.scratch = scratch
        self.records = {}
        self.lookups = []
        if REPLIES.exists():
            for record in map(json.loads, REPLIES.read_text().splitlines()):
                self.records[record["key"]] = record
        self.previous_cost = sum(
            decision_cost(json.loads(line)["response"]["usage"])
            for line in RECORDS.read_text().splitlines()
        )

    def accepts(self, kind, evidence, target, prefix):
        body = {
            "model": MODEL,
            "input": json.dumps(
                {
                    **({"earlier sentences for reference": prefix} if prefix is not None else {}),
                    "evidence": evidence,
                    "requested premise" if kind == "bridge" else "earlier result": target,
                },
                ensure_ascii=False,
            ),
            "questions": [{"type": "predicate", "name": kind, "instructions": INSTRUCTIONS[kind]}],
        }
        if prefix is not None:
            body["questions"][0]["instructions"] += (
                " Use earlier sentences only to resolve references. The evidence itself must "
                "support this relation; a conclusion cannot prove its own premise."
            )
        key = request_key(body)
        self.lookups.append(key)
        record = self.records.get(key)
        client = None
        if not record:
            if not self.live:
                raise ValueError(f"Missing recorded transition {key}")
            from openai import OpenAI

            spent = self.previous_cost + sum(
                decision_cost(r["response"]["usage"]) for r in self.records.values()
            )
            if spent + (2048 + len(json.dumps(body).encode())) * 0.125e-6 > 0.50:
                raise ValueError("Cumulative issue budget exhausted")
            client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], max_retries=0, timeout=45)
        backend = DecisionsBackend(
            load_config().llm["pricing"],
            client=client,
            recordings={key: record["response"]} if record else None,
        )
        backend.cache = ResponseCache(self.scratch)
        start = monotonic()
        score = backend.answers(body, [kind], kind)[kind]
        if not record:
            record = dict(
                key=key,
                body=body,
                ms=round(1000 * (monotonic() - start)),
                response=backend.responses[key],
            )
            with REPLIES.open("a") as stream:
                print(json.dumps(record, ensure_ascii=False), file=stream)
            self.records[key] = record
        return score is not None and score >= 0.5


def read(rows, priors, gate=None, *, evict=False, contextual=False):
    # Facts and validated aliases carry immutable source IDs. History is never rewritten.
    facts = {p["id"]: {**p, "source": "prior"} for p in priors}
    pending = {}
    history = []
    qualified = {}
    for number, row in enumerate(rows, 1):
        start = max(int(evict), number - 4)
        prefix = [r["text"] for r in rows[start : number - 1]] if contextual else None
        source = f"s{number}"
        links = []
        status = "fact"
        if need := row.get("needs"):
            known = facts.get(need)
            if not known and gate:
                for candidate in facts.values():
                    if candidate["topic"] == row["topic"] and gate.accepts(
                        "bridge", candidate["text"], row["premise"], prefix
                    ):
                        known = candidate
                        break
            if known:
                status = "link"
                facts[need] = known
                links.append(known["source"])
            else:
                status = "gap"
                pending[source] = row
        else:
            facts[row["id"]] = {**row, "source": source}
            for origin, missing in list(pending.items()):
                exact = row["id"] == missing["needs"]
                if exact or (
                    gate
                    and row["topic"] == missing["topic"]
                    and gate.accepts("bridge", row["text"], missing["premise"], prefix)
                ):
                    status = "repair"
                    links.append(origin)
                    facts[missing["needs"]] = facts[row["id"]]
                    del pending[origin]
            earlier = facts.get(row.get("assess"))
            if earlier and gate and gate.accepts("revision", row["text"], earlier["text"], prefix):
                status = "revision"
                links.append(earlier["source"])
                qualified[earlier["source"]] = source

        history.append(
            dict(
                source=source,
                status=status,
                links=links,
                pending=list(pending),
                qualified=dict(qualified),
            )
        )
        if evict and number == 1:
            facts.clear()
    return history


def display(history):
    # Render two citations from accumulated events; never call the model at EOF.
    for event in reversed(history):
        if event["status"] in ("repair", "revision"):
            return [event["links"][0], event["source"]]
    last = history[-1]
    if last["pending"]:
        return last["pending"][:2]
    citations = [s for s in last["links"] if s != "prior"][:1]
    citations.append(last["source"])
    return citations


def run(live):
    cases = json.loads((DATA / "transitions.json").read_text())
    with TemporaryDirectory() as scratch:
        gate = SemanticGate(live, Path(scratch))
        for case in cases:
            for reader, expected in case["expected"].items():
                priors = case["expert_prior"] if reader == "expert" else []
                for mode in ("exact", "gated", "contextual"):
                    start = len(gate.lookups)
                    history = read(
                        case["rows"],
                        priors,
                        gate if mode != "exact" else None,
                        contextual=mode == "contextual",
                    )
                    end = len(gate.lookups)
                    # A truncated document must give the same historical records as the
                    # corresponding prefix of a longer one, including pending and repair IDs.
                    for stop in range(1, len(history)):
                        prefix_history = read(
                            case["rows"][:stop],
                            priors,
                            gate if mode != "exact" else None,
                            contextual=mode == "contextual",
                        )
                        if prefix_history != history[:stop]:
                            raise AssertionError(f"Prefix changed: {case['id']} at {stop}")
                    correct = [
                        i
                        for i, (event, label) in enumerate(zip(history, expected, strict=True), 1)
                        if event["status"] == label
                    ]
                    central = case["expected_evidence"]
                    visible = display(history)
                    item = dict(
                        doc=case["id"],
                        reader=reader,
                        mode=mode,
                        history=history,
                        correct=correct,
                        coverage=len(set(central) & set(correct)),
                        display=visible,
                        display_hits=sum(f"s{i}" in visible and i in correct for i in central),
                        lookups=gate.lookups[start:end],
                    )
                    if case["id"] == "shoreline" and reader == "novice":
                        item["forced_eviction"] = read(
                            case["rows"],
                            priors,
                            gate if mode != "exact" else None,
                            contextual=mode == "contextual",
                            evict=True,
                        )
                    print(json.dumps(item, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    run(parser.parse_args().record)
