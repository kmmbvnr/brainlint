"""Bounded public-only #308 trial. Default mode replays local responses."""

import argparse
import hashlib
import json
from pathlib import Path

from openai import OpenAI

HERE = Path(__file__).resolve().parent
MODEL = "gpt-6-luna"
LIMIT = 20_000_000  # nanodollars ($0.02)
MAX_CALLS = 46
MAX_OUTPUT = 640

PROMPT = """Read the supplied public text only up through the candidate. Does this evidence
actually answer the question? Return direct=answered, open, or uncertain. For the request and
the candidate separately extract a short English field ID for what is requested or actually
supplied (e.g. status versus duration), a literal field quote, and all limiting scope/roles.
For each give a role ID, the exact local value and a verbatim quote containing it. For the
candidate give a verbatim result/command as value_quote. Preserve the owners, property, time,
source and destination. When documented syntax specifies operand order, bind each actual operand
to its documented role. Identical role or field meanings use the same English ID across frames.
Value strings and all quotes must remain in their source language; do not translate literals.
If missing, use empty strings/arrays. Do not treat a plausible but unrelated example as an answer.
Question quotes come from the supplied question; candidate quotes must come from the candidate."""
STR = {"type": "string"}


def obj(properties):
    return dict(
        type="object", properties=properties, required=list(properties), additionalProperties=False
    )


ROLE = obj(dict(role=STR, value=STR, quote=STR))
FRAME = dict(field=STR, field_quote=STR, scope=dict(type="array", items=ROLE))
SCHEMA = obj(
    dict(
        direct=dict(type="string", enum=["answered", "open", "uncertain"]),
        request=obj(FRAME),
        candidate=obj(dict(**FRAME, value_quote=STR)),
    )
)


def binding(frame, text):
    if not frame["field_quote"] or frame["field_quote"] not in text or not frame["field"]:
        return None
    roles = {}
    for pair in frame["scope"]:
        name, value, quote = (pair[k] for k in ("role", "value", "quote"))
        if not name or name in roles or not value or value not in quote or quote not in text:
            return None
        roles[name] = value
    return roles


def verdict(inp, output):
    req, cand = output["request"], output["candidate"]
    required = binding(req, inp["question"])
    supplied = binding(cand, inp["candidate"])
    grounded = (
        required is not None
        and supplied is not None
        and req["field"] == cand["field"]
        and bool(cand["value_quote"])
        and cand["value_quote"] in inp["candidate"]
        and all(supplied.get(k) == v for k, v in required.items())
    )
    return {"direct": output["direct"], "structured": grounded}


def load_inputs():
    raw = (HERE.parent / "public-pilot" / "inputs.json").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "67bd9f3ec209f333487fad885f62bdfca891c2b9c7828d146c156dbc1f053768"
    ):
        raise ValueError("Public input digest mismatch")
    inputs = {}
    for item in json.loads(raw):
        assert set(item) == {"id", "lang", "prefix", "question", "candidate"}
        assert item["lang"] in {"en", "ru"} and item["id"] not in inputs
        inputs[item["id"]] = {
            "lang": item["lang"],
            "prefix": item["prefix"],
            "question": item["question"],
            "candidate": item["candidate"] or "",
        }
    assert 0 < len(inputs) <= MAX_CALLS
    return inputs


def trial(live):
    inputs = load_inputs()
    results = HERE / "responses.jsonl"
    rows = []
    if live:
        client = OpenAI(max_retries=0, timeout=60)
        # Opening exclusively prevents restarting a paid acquisition by accident.
        with results.open("x") as sink:
            spent = 0
            for key, row in inputs.items():
                message = json.dumps(row, ensure_ascii=False)
                input_bound = len((PROMPT + message + json.dumps(SCHEMA)).encode()) + 1024
                reserve = input_bound * 100 + MAX_OUTPUT * 500
                if spent + reserve > LIMIT:
                    break

                # An interrupted/failed call is counted at its full reservation.
                def write(event):
                    sink.write(json.dumps(event, ensure_ascii=False) + "\n")
                    sink.flush()

                write(dict(event="attempt", key=key, reserved=reserve))
                spent += reserve
                try:
                    resp = client.responses.create(
                        model=MODEL,
                        instructions=PROMPT,
                        input=message,
                        store=False,
                        reasoning={"effort": "none"},
                        max_output_tokens=MAX_OUTPUT,
                        text={
                            "format": {
                                "type": "json_schema",
                                "name": "answer_fields",
                                "strict": True,
                                "schema": SCHEMA,
                            }
                        },
                    )
                except Exception as err:
                    write(dict(event="unavailable", key=key, error=type(err).__name__))
                    continue
                tokens = [resp.usage.input_tokens, resp.usage.output_tokens]
                cost = tokens[0] * 100 + tokens[1] * 500
                write(
                    dict(
                        event="response",
                        key=key,
                        model=resp.model,
                        tokens=tokens,
                        conservative_nanodollars=cost,
                        text=resp.output_text,
                    )
                )
                if cost > reserve:
                    raise RuntimeError(
                        "usage exceeded conservative reservation; acquisition stopped"
                    )
                spent += cost - reserve
    for line in results.read_text().splitlines():
        event = json.loads(line)
        if event["event"] == "response":
            try:
                v = verdict(inputs[event["key"]], json.loads(event["text"]))
            except (KeyError, TypeError, ValueError):
                v = {"direct": "unavailable", "structured": None}
            rows.append((event["key"], v))
    print(json.dumps(dict(rows), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    trial(parser.parse_args().live)
