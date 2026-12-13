"""Transport, recording and accounting for the optional Decisions layouts."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
import threading
from concurrent.futures import ThreadPoolExecutor

from brainlint.backends import BackendError
from brainlint.llm import ResponseCache, Usage, cache_dir, offline

MODEL = "gpt-6-luna"
INSTRUCTION = "Does this step serve no practical purpose for the specified reading goal?"


# Preserve the measured expanded #24 request (including question order).
PROMPTS = {
    "MIS001": "Does the step contradict a belief this reader still holds without addressing it?",
    "LOD003": "Is a term unknown to this reader used as known, without an introduction?",
    "LOD002": "Does this inference need a missing premise beyond the reader's knowledge?",
    "QUD001": "Is this the first unmotivated mechanism in a run, answering no pending question?",
    "MEM001": "Is a previously taught cold concept referred to without a sufficient reminder?",
    "LOD001": "Does distinct unknown, level-one or cold concept count exceed the load ceiling?",
    "RED001": "Is this filler or paraphrase that adds no claim and introduces no concept?",
    "RED002": INSTRUCTION,
}


def _reader(persona, state):
    reader = state.model_dump(mode="json", exclude_defaults=True)
    # These sets are unordered in ReaderState. Keep the request and its cache key reproducible.
    for field in ("beliefs", "claims"):
        if field in reader:
            reader[field].sort()
    return {"persona": persona.model_dump(mode="json"), "state": reader}


def layout_body(sentence, extraction, readers, rules):
    payload = {
        "sentence": sentence.text,
        "extraction": extraction.model_dump(mode="json", exclude_defaults=True),
        "readers": {p.id: _reader(p, state) for p, state in readers},
    }
    return {
        "model": MODEL,
        "input": json.dumps(payload, ensure_ascii=False, sort_keys=True),
        "questions": [
            {
                "type": "predicate",
                "name": f"{p.id}_{rule}",
                "instructions": f"For reader {p.id}: {PROMPTS[rule]}",
            }
            for p, _ in readers
            for rule in rules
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


class DecisionsBackend:
    def __init__(self, pricing, *, client=None, recordings=None, vote_k: int = 1):
        if vote_k < 1:
            raise ValueError("vote_k must be >= 1")
        self.client = client
        self.recordings = recordings
        self.vote_k = vote_k
        self.cache = ResponseCache(cache_dir() / "decisions")
        self.usage = Usage(model=MODEL, pricing=pricing)
        self.gate_records = None
        self.responses = {}
        self.replayed = 0
        self.refusals = 0
        self.written = 0
        self._lock = threading.Lock()

    def evaluate(self, sentence, extraction, persona, state):
        body = layout_body(sentence, extraction, [(persona, state)], ["RED002"])
        name = body["questions"][0]["name"]
        return self.answers(body, [name], f"RED002 decision for {sentence.id}, {persona.id}")[name]

    def _post_once(self, body, names):
        try:
            response = self.client.post("/decisions", cast_to=dict, body=body)
        except Exception as exc:
            raise BackendError(f"OpenAI Decisions request failed: {type(exc).__name__}") from exc
        usage = response.get("usage", {})
        details = usage.get("input_tokens_details", {})
        parsed = {name: probability(response, name) for name in names}
        with self._lock:
            self.written += details.get("cache_write_tokens", 0)
            self.usage.add({**usage, "cached_input_tokens": details.get("cached_tokens", 0)})
        return response, parsed

    def answers(self, body, names, description):
        key = request_key(body)
        cache_key = key if self.vote_k == 1 else f"{key}:v{self.vote_k}"
        if self.recordings is not None:
            if key not in self.recordings:
                raise BackendError(f"no recorded {description}")
            response = self.recordings[key]
            with self._lock:
                self.replayed += 1
        elif (response := self.cache.get(cache_key)) is not None:
            with self._lock:
                self.usage.cache_hits += 1
        else:
            if offline() or self.client is None:
                raise BackendError(f"no cached {description}")
            if self.vote_k == 1:
                response, _ = self._post_once(body, names)
            else:
                with ThreadPoolExecutor(max_workers=self.vote_k) as pool:
                    replicates = list(
                        pool.map(lambda _i: self._post_once(body, names), range(self.vote_k))
                    )
                agg_answers = []
                for name in names:
                    vals = [p[name] for _, p in replicates if p[name] is not None]
                    if vals:
                        agg_answers.append(
                            {
                                "type": "predicate",
                                "name": name,
                                "probability": float(statistics.median(vals)),
                            }
                        )
                    else:
                        agg_answers.append({"type": "refusal", "name": name})
                response = {"answers": agg_answers}
            self.cache.put(cache_key, response)
        answers = {name: probability(response, name) for name in names}
        with self._lock:
            if self.gate_records is not None and "not_resolved_immediately" in names:
                payload = json.loads(body["input"])
                rule = payload["candidate_finding"]["rule"]
                self.gate_records[description, rule] = payload, answers.copy()
            self.responses[key] = response
            self.refusals += sum(p is None for p in answers.values())
        return answers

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
