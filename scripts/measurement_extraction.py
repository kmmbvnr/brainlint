"""Paired #157 prefix study. Default mode replays recorded response text offline."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

DATA = Path(__file__).resolve().parents[1] / "docs/research/measurement-extraction"
INPUT_HASH = "ce8de4e7c740c16304f35ec012e0e332a03b9f0a905c6bdac810696b506a8451"
PROMPT = """Read through the final sentence only. Evaluate that sentence for a target reader
with ordinary counting/comparison knowledge and no unstated local results. Use the language
of the passage. A reported observation may stand as evidence. When a conclusion goes beyond
observations already given, specify the exact missing observable outcome, conditions,
population or comparison. Performing a test is distinct from reporting its outcome.
Accept implicit sufficient premises. Abstain on nonempirical steps or ambiguity. If a
previously flagged gap is now repaired, identify it by sentence id. For support or repair
quote the actual evidence from the prefix and give its sentence id. Never invent an
observation or treat the conclusion itself as its own evidence. Return one decision."""
FIELDS = {
    "kind": {"type": "string", "enum": ["gap", "support", "repair", "abstain"]},
    "measurement": {"type": "string"},
    "evidence_id": {"type": "string"},
    "evidence_quote": {"type": "string"},
    "repairs_id": {"type": "string"},
}


def dump(path, obj):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    pending.replace(path)


class Calls:
    def __init__(self, live, *, directory=DATA, budget=0.10, max_calls=68):
        self.responses = self
        self.path = directory / "responses.json"
        self.budget = budget
        self.max_calls = max_calls
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.client = None
        if live:
            from openai import OpenAI

            if os.environ.get("BRAINLINT_OFFLINE") == "1":
                raise ValueError("offline mode requested")
            self.client = OpenAI(max_retries=0, timeout=60)

    def create(self, **kwargs):
        kwargs["max_output_tokens"] = 1100
        payload = json.dumps(kwargs, sort_keys=True, ensure_ascii=False).encode()
        key = hashlib.sha256(payload).hexdigest()
        if key not in self.rows:
            reserve = (len(payload) + 2048) * 1e-7 + 1100 * 5e-7
            spent = sum(r["charge"] for r in self.rows.values())
            if (
                self.client is None
                or spent + reserve > self.budget
                or len(self.rows) >= self.max_calls
            ):
                raise ValueError("offline miss or budget exhausted")
            # Persist the reservation before dispatch so an interrupted request stays charged.
            self.rows[key] = {"charge": reserve}
            dump(self.path, self.rows)
            result = self.client.responses.create(**kwargs)
            usage = result.usage
            cached = usage.input_tokens_details.cached_tokens
            charge = (
                (usage.input_tokens - cached) * 1e-7 + cached * 1e-8 + usage.output_tokens * 5e-7
            )
            self.rows[key] = dict(
                text=result.output_text,
                input=usage.input_tokens,
                cached=cached,
                output=usage.output_tokens,
                charge=charge,
                model=result.model,
            )
            dump(self.path, self.rows)
        r = self.rows[key]
        return SimpleNamespace(
            output_text=r["text"],
            usage=SimpleNamespace(
                input_tokens=r["input"],
                output_tokens=r["output"],
                input_tokens_details=SimpleNamespace(cached_tokens=r["cached"]),
            ),
        )


class NoCache:
    def key(self, *args, **kwargs):
        return ""

    def get(self, key):
        return None

    def put(self, key, entry):
        pass


def run(live):
    data = DATA / "inputs.json"
    if hashlib.sha256(data.read_bytes()).hexdigest() != INPUT_HASH:
        raise ValueError("unapproved input")
    calls = Calls(live)
    predictions = {}
    for case, text in json.loads(data.read_text()).items():
        config = load_config(overrides={"lang": "en" if case.startswith("E") else "ru"})
        extractor = make_openai_extractor(config.llm, client=calls)
        extractor.cache = NoCache()
        extractor.offline_only = False  # Calls enforces offline replay at the transport.
        result = lint(make_source(case, text, "markdown"), config, extractor, RuleDecider(config))
        history = result.analysis.reader_outcomes[0]["history"]
        prefix = {}
        prior = []
        rows = []
        for step in result.analysis.steps:
            s = step.sentence
            prefix[s.id] = s.text
            payload = {"heading": text.splitlines()[0], "sentences": prefix, "earlier_gaps": prior}
            response = calls.create(
                model=config.llm["model"],
                reasoning={"effort": "none"},
                store=False,
                input=[
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "measurement",
                        "strict": True,
                        "schema": {
                            "type": "object",
                            "properties": FIELDS,
                            "required": list(FIELDS),
                            "additionalProperties": False,
                        },
                    }
                },
            )
            candidate = json.loads(response.output_text)
            if candidate["kind"] == "gap":
                prior.append({"id": s.id, "measurement": candidate["measurement"]})
            baseline = [
                e
                for e in history
                if e["sentence"] == s.id and e["kind"] in ("gap", "connection", "repair")
            ]
            rows.append(
                dict(
                    sentence=s.id,
                    span=s.span,
                    text=s.text,
                    A=baseline,
                    B=candidate,
                    diagnostics=[
                        d.to_dict() for d in result.diagnostics if d.metrics.get("sentence") == s.id
                    ],
                )
            )
        predictions[case] = rows
    print(json.dumps(predictions, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    run(parser.parse_args().live)
