"""Experimental per-reader Decisions predicate for RED002 (#24/#32)."""

from __future__ import annotations

import hashlib
import json
import math

from brainlint.backends import BackendError
from brainlint.llm import ResponseCache, Usage, cache_dir, offline

MODEL = "gpt-6-luna"
INSTRUCTION = "Does this step serve no practical purpose for the specified reading goal?"


def request_body(sentence, extraction, persona, state):
    reader = state.model_dump(mode="json", exclude_defaults=True)
    # These sets are unordered in ReaderState. Keep the request and its cache key reproducible.
    for field in ("beliefs", "claims"):
        if field in reader:
            reader[field].sort()
    payload = {
        "sentence": sentence.text,
        "extraction": extraction.model_dump(mode="json", exclude_defaults=True),
        "readers": {persona.id: {"persona": persona.model_dump(mode="json"), "state": reader}},
    }
    return {
        "model": MODEL,
        "input": json.dumps(payload, ensure_ascii=False, sort_keys=True),
        "questions": [
            {
                "type": "predicate",
                "name": f"{persona.id}_RED002",
                "instructions": f"For reader {persona.id}: {INSTRUCTION}",
            }
        ],
    }


def request_key(body):
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def probability(response, name):
    answers = [item for item in response.get("answers", []) if item.get("name") == name]
    if len(answers) == 1:
        item = answers[0]
        if item.get("type") == "refusal":
            return None
        value = item.get("probability")
        if (
            item.get("type") == "predicate"
            and type(value) in (int, float)
            and math.isfinite(value)
            and 0 <= value <= 1
        ):
            return value
    raise BackendError(f"invalid Decisions response for {name}")


class GoalPredicate:
    def __init__(self, pricing, *, client=None, recordings=None):
        self.client = client
        self.recordings = recordings
        self.cache = ResponseCache(cache_dir() / "decisions")
        self.usage = Usage(model=MODEL, pricing=pricing)
        self.responses = {}
        self.replayed = 0
        self.refusals = 0
        self.written = 0

    def evaluate(self, sentence, extraction, persona, state):
        body = request_body(sentence, extraction, persona, state)
        key = request_key(body)
        name = body["questions"][0]["name"]
        if self.recordings is not None:
            if key not in self.recordings:
                raise BackendError(f"no recorded RED002 decision for {sentence.id}, {persona.id}")
            response = self.recordings[key]
            self.replayed += 1
        elif (response := self.cache.get(key)) is not None:
            self.usage.cache_hits += 1
        else:
            if offline() or self.client is None:
                raise BackendError(f"no cached RED002 decision for {sentence.id}, {persona.id}")
            try:
                response = self.client.post("/decisions", cast_to=dict, body=body)
            except Exception as exc:
                raise BackendError(
                    f"OpenAI Decisions request failed: {type(exc).__name__}"
                ) from exc
            usage = response.get("usage", {})
            details = usage.get("input_tokens_details", {})
            self.written += details.get("cache_write_tokens", 0)
            self.usage.add({**usage, "cached_input_tokens": details.get("cached_tokens", 0)})
            probability(response, name)
            self.cache.put(key, response)
        p = probability(response, name)
        self.responses[key] = response
        self.refusals += int(p is None)
        return p

    def summary(self):
        data = self.usage.to_dict()
        data.pop("prompt_version")
        cost = data["estimated_cost_usd"]
        if cost is not None:
            # Research #24: 30-minute cache writes cost 1.25x the ordinary input rate.
            price = self.usage.pricing[MODEL]["input"]
            data["estimated_cost_usd"] = round(cost + self.written * price * 0.25 / 1e6, 6)
        return {
            **data,
            "cache_write_tokens": self.written,
            "replayed": self.replayed,
            "refusals": self.refusals,
        }
