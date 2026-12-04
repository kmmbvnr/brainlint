#!/usr/bin/env python3
"""Live probe of the OpenAI extraction call and the Decisions API (issue #2).

Runs at most 15 calls (hard cap 20) on three short texts from this repository:

* ``examples/en/event-loop.md``           English, question opened and answered
* ``examples/ru/hash-table.md``           Russian, question opened and answered
* ``tests/golden/ru-05-misconception.md`` Russian, sentence 3 contradicts a misconception

For each text it reads the first three sentences. Each sentence goes to one extraction call
(Responses API, strict JSON schema, ``gpt-6-luna``, reasoning effort ``none``), and sentences 2
and 3 go to one Decisions call each. It records the request body, response body, latency and
token usage per call under ``docs/research/probes/<date>/``. It never records request headers
or the API key.

Usage::

    uv run python scripts/probe_openai.py         # dry run: planned requests, no network
    uv run python scripts/probe_openai.py --live  # needs OPENAI_API_KEY in the environment

The budget guard stops before any call that would exceed 20 calls or an estimated $1.00.
Standard-tier prices are hard-coded from the official pages on 2026-12-04, see
docs/research/openai-apis.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MODEL = "gpt-6-luna"
MAX_CALLS = 20
MAX_USD = 1.00
# USD per 1M tokens, Standard tier, prompts under 272K tokens (gpt-6-luna model page;
# Decisions guide: input only, output not charged).
PRICE = {
    "responses": {"input": 0.10, "cached": 0.01, "output": 0.50},
    "decisions": {"input": 0.10, "cached": 0.01, "output": 0.0},
}
# Worst case per call used by the guard before a call is made (tokens).
GUARD_TOKENS = {"responses": (6000, 2000), "decisions": (4000, 0)}

ROLES = [
    "definition",
    "mechanism",
    "example",
    "analogy",
    "recap",
    "transition",
    "open_question",
    "filler",
    "instruction",
    "claim",
    "motivation",
    "paraphrase",
]  # 8 roles from CONCEPT.md + 4 from D12

CASES = [
    {
        "id": "en-event-loop",
        "lang": "en",
        "source": "examples/en/event-loop.md",
        "misconceptions": [],
    },
    {
        "id": "ru-hash-table",
        "lang": "ru",
        "source": "examples/ru/hash-table.md",
        "misconceptions": [],
    },
    {
        "id": "ru-misconception",
        "lang": "ru",
        "source": "tests/golden/ru-05-misconception.md",
        "misconceptions": [
            {
                "id": "transaction_is_snapshot",
                "text": "Повторный SELECT внутри одной транзакции всегда возвращает те же данные, "
                "что и первый.",
            }
        ],
    },
]

EXTRACTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "introduced",
        "used_as_known",
        "prerequisites",
        "role",
        "questions_opened",
        "questions_closed",
        "misconceptions",
        "claims",
    ],
    "properties": {
        "introduced": {"type": "array", "items": {"$ref": "#/$defs/mention"}},
        "used_as_known": {"type": "array", "items": {"$ref": "#/$defs/mention"}},
        "prerequisites": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["concept", "stated_in_text"],
                "properties": {
                    "concept": {"type": "string"},
                    "stated_in_text": {"type": "boolean"},
                },
            },
        },
        "role": {"type": "string", "enum": ROLES},
        "questions_opened": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "text"],
                "properties": {"id": {"type": "string"}, "text": {"type": "string"}},
            },
        },
        "questions_closed": {"type": "array", "items": {"type": "string"}},
        "misconceptions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "relation"],
                "properties": {
                    "id": {"type": "string"},
                    "relation": {"type": "string", "enum": ["contradicts", "addresses", "none"]},
                },
            },
        },
        "claims": {"type": "array", "items": {"type": "string"}},
    },
    "$defs": {
        "mention": {
            "type": "object",
            "additionalProperties": False,
            "required": ["id", "surface"],
            "properties": {"id": {"type": "string"}, "surface": {"type": "string"}},
        }
    },
}

EXTRACTION_INSTRUCTIONS = """\
You extract the structure of ONE sentence of an explanatory text. You see only the text read so
far, summarised as state, and the current sentence. Never judge difficulty or clarity.
Return:
- introduced: concepts this sentence defines or explains here (snake_case ASCII ids).
- used_as_known: concepts the sentence uses without explaining them. Reuse ids from the state.
- prerequisites: knowledge the sentence relies on; stated_in_text=true only if the text so far
  states it.
- role: the sentence's rhetorical role.
- questions_opened: questions this sentence raises for a reader (explicit or implied).
- questions_closed: ids of open questions from the state that this sentence answers.
- misconceptions: for each watch-list item, whether the sentence contradicts it, addresses it
  (corrects it explicitly), or neither.
- claims: the sentence's atomic factual claims, one short clause each, in the text's language.
"""


def sentences(case: dict, limit: int = 3) -> list[str]:
    """First prose lines of a markdown file, one sentence per line in these fixtures."""
    out = []
    in_code = False
    for line in (ROOT / case["source"]).read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line.strip() or line.startswith("#"):
            continue
        out.append(line.strip())
        if len(out) == limit:
            break
    return out


def extraction_body(case: dict, state: dict, sentence: str) -> dict:
    context = {
        "language": case["lang"],
        "known_concepts": state["concepts"],
        "open_questions": state["open_questions"],
        "previous_sentence": state["previous"],
        "misconception_watch_list": case["misconceptions"],
    }
    return {
        "model": MODEL,
        "store": False,  # D24: users' texts are not stored at OpenAI
        "reasoning": {"effort": "none"},
        "input": [
            {"role": "developer", "content": EXTRACTION_INSTRUCTIONS},
            {
                "role": "user",
                "content": "STATE:\n"
                + json.dumps(context, ensure_ascii=False)
                + "\n\nSENTENCE:\n"
                + sentence,
            },
        ],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "sentence_extraction",
                "strict": True,
                "schema": EXTRACTION_SCHEMA,
            }
        },
    }


def decisions_body(case: dict, state: dict, sentence: str) -> dict:
    questions = [
        {
            "type": "choice",
            "name": "role",
            "instructions": "What is the rhetorical role of the CURRENT sentence?",
            "choices": [{"value": r} for r in ROLES],
        },
        {
            "type": "predicate",
            "name": "restates_previous",
            "instructions": "Does the CURRENT sentence only restate what the PREVIOUS sentence "
            "already said, adding no new fact?",
        },
    ]
    for q in state["open_questions"]:
        questions.append(
            {
                "type": "predicate",
                "name": f"answers_{q['id']}"[:64],
                "instructions": f"Does the CURRENT sentence answer this question: {q['text']}",
            }
        )
    for m in case["misconceptions"]:
        questions.append(
            {
                "type": "predicate",
                "name": f"contradicts_{m['id']}"[:64],
                "instructions": "Does the CURRENT sentence state or imply something that "
                f"contradicts this belief: {m['text']}",
            }
        )
    return {
        "model": MODEL,
        "input": f"PREVIOUS: {state['previous']}\nCURRENT: {sentence}",
        "questions": questions,
    }


def post(path: str, body: dict, key: str) -> tuple[int, dict, float]:
    req = urllib.request.Request(
        f"{API}/{path}",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status, payload = resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        status = exc.code
        try:
            payload = json.load(exc)
        except ValueError:
            payload = {"error": {"message": f"HTTP {exc.code}, non-JSON body"}}
    return status, payload, (time.perf_counter() - start) * 1000


def cost(kind: str, usage: dict) -> float:
    p = PRICE[kind]
    inp = usage.get("input_tokens", 0)
    cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
    out = usage.get("output_tokens", 0)
    return ((inp - cached) * p["input"] + cached * p["cached"] + out * p["output"]) / 1e6


def output_json(response: dict) -> dict | None:
    for item in response.get("output", []):
        for part in item.get("content", []) or []:
            if part.get("type") == "output_text":
                try:
                    return json.loads(part["text"])
                except (KeyError, ValueError):
                    return None
    return None


SECRET = re.compile(r"sk-[A-Za-z0-9_-]{8,}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="call the API (needs OPENAI_API_KEY)")
    args = ap.parse_args()
    key = os.environ.get("OPENAI_API_KEY", "")
    if args.live and not key:
        print("OPENAI_API_KEY is not set; refusing to run live.", file=sys.stderr)
        return 2

    today = dt.date.today().isoformat()
    outdir = ROOT / "docs" / "research" / "probes" / today
    records, calls, spent = [], 0, 0.0

    for case in CASES:
        state = {"concepts": [], "open_questions": [], "previous": ""}
        for index, sentence in enumerate(sentences(case), start=1):
            plan = [("responses", extraction_body(case, state, sentence))]
            if index > 1:
                plan.append(("decisions", decisions_body(case, state, sentence)))
            extraction = None
            for kind, body in plan:
                guard_in, guard_out = GUARD_TOKENS[kind]
                worst = (guard_in * PRICE[kind]["input"] + guard_out * PRICE[kind]["output"]) / 1e6
                if calls + 1 > MAX_CALLS or spent + worst > MAX_USD:
                    print(f"budget guard: stop before call {calls + 1} (spent ${spent:.4f})")
                    break
                record = {
                    "case": case["id"],
                    "sentence_index": index,
                    "endpoint": f"/v1/{kind}",
                    "model": MODEL,
                    "request": body,
                }
                if not args.live:
                    print(
                        f"[dry] {case['id']} s{index} {kind}: "
                        f"{len(json.dumps(body, ensure_ascii=False))} chars of JSON"
                    )
                    calls += 1
                    continue
                status, response, ms = post(kind, body, key)
                calls += 1
                usage = response.get("usage") or {}
                spent += cost(kind, usage)
                record.update(
                    {
                        "date": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                        "http_status": status,
                        "latency_ms": round(ms),
                        "usage": usage,
                        "estimated_usd": round(cost(kind, usage), 6),
                        "response": response,
                    }
                )
                records.append(record)
                print(
                    f"{case['id']} s{index} {kind}: HTTP {status}, {ms:.0f} ms, "
                    f"in={usage.get('input_tokens')} out={usage.get('output_tokens')}"
                )
                if kind == "responses" and status == 200:
                    extraction = output_json(response)
            # Advance the state from the extraction, or from nothing on a dry run.
            if extraction:
                for m in extraction.get("introduced", []) + extraction.get("used_as_known", []):
                    if m["id"] not in state["concepts"]:
                        state["concepts"].append(m["id"])
                closed = set(extraction.get("questions_closed", []))
                state["open_questions"] = [
                    q for q in state["open_questions"] if q["id"] not in closed
                ] + extraction.get("questions_opened", [])
            state["previous"] = sentence

    print(f"calls: {calls}, estimated cost: ${spent:.4f}")
    if args.live and records:
        text = json.dumps(records, ensure_ascii=False, indent=2)
        if key in text or SECRET.search(text):
            print("refusing to write: a key-like string is in the records", file=sys.stderr)
            return 1
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / "probe.json").write_text(text + "\n", encoding="utf-8")
        print(f"wrote {outdir / 'probe.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
