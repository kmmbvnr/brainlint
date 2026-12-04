"""Paired #162 prefix study. Default mode replays recorded response text offline."""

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

DATA = Path(__file__).resolve().parents[1] / "docs/research/instruction-dependency"
INPUT_HASH = "afb721a5f20a9111bfb87f36ff0fdfab49f44ed81a7084059eae64481bea19e8"
PROMPT = """Read up to the final sentence with the given reader prior. At this sentence only,
flag an instruction if carrying it out depends on an earlier unanswered question about how
to observe a condition. Identify that exact question and instruction by id. Explain the
observable criterion the author needs to supply in the passage language. Do not invent a
specific indicator. An unrelated indicator does not establish the needed condition. A reader
who already knows the criterion can proceed. A question alone or an independent instruction
is not blocked. If the current sentence supplies the criterion after a previously flagged
instruction, link the repair to the original instruction and question. Preserve earlier gaps.
Otherwise abstain. Use empty strings for inapplicable fields."""
FIELDS = {
    "kind": {"type": "string", "enum": ["gap", "repair", "abstain"]},
    "question_id": {"type": "string"},
    "instruction_id": {"type": "string"},
    "observation": {"type": "string"},
    "repair_id": {"type": "string"},
}


def dump(path, obj):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    pending.replace(path)


class Calls:
    def __init__(self, live):
        self.responses = self
        self.path = DATA / "responses.json"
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
            if self.client is None or spent + reserve > 0.05 or len(self.rows) >= 84:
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
    for case, item in json.loads(data.read_text()).items():
        text = item["text"]
        reader = {
            "id": "target",
            "stereotype": item["reader_prior"],
            "audience": "primary",
            "load_ceiling": 3,
            "informativeness_floor": 0,
        }
        config = load_config(overrides={"lang": item["lang"], "personas": [reader]})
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
            payload = {
                "reader_prior": item["reader_prior"],
                "heading": text.splitlines()[0],
                "sentences": prefix,
                "earlier_gaps": prior,
            }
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
                        "name": "dependency",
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
                prior.append(
                    {
                        "id": s.id,
                        "question_id": candidate["question_id"],
                        "observation": candidate["observation"],
                    }
                )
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
                    opened=[q.id for q in step.extraction.questions_opened],
                    closed=step.extraction.questions_closed,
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
