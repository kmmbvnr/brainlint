"""Isolated prefix-only comparator for #235. No shipped rules are replaced."""

import argparse
import json
from pathlib import Path

from brainlint.diagnostics import LineIndex
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.report import format_text
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from brainlint.splitter import split_source
from scripts.measurement_extraction import Calls, NoCache
from scripts.operation_binding import BASE, FIELDS, PROMPT, settings

DATA = BASE / "task-evidence"
INSTRUCTIONS = """
Use id ONLY for a vocabulary key. support and repairs are earlier sentence IDs.
For a task classify the availability of this specific owner/result mapping in the prefix
as supplied, missing, or unknown. Absence needs an explicit missing judgment. If supplied,
identify the teaching sentence. A direct instruction specifies the action completely.
Classify an instruction as ambiguous only when the requested owner or result is
underspecified. Uncertainty in your own analysis is unknown. Use unknown for availability
outside a task. A task can have a clear target even if the reader cannot compute it.
"""


def fields(concepts, prefix):
    def choice(values):
        return {"type": "string", "enum": list(values)}

    refs = choice(["", *prefix])
    return {
        **FIELDS,
        "kind": choice([*FIELDS["kind"]["enum"], "unknown"]),
        "id": choice(["", *sorted(concepts)]),
        "support": refs,
        "repairs": refs,
        "availability": choice(["supplied", "missing", "unknown"]),
    }


def observe(calls, case, prefix, sentence):
    props = fields(case["concepts"], prefix)
    payload = {
        "vocabulary": dict(sorted(case["concepts"].items())),
        "before": prefix,
        "current": {sentence.id: sentence.text},
    }
    response = calls.create(
        model="gpt-6-luna",
        store=False,
        reasoning={"effort": "none"},
        input=[
            {"role": "system", "content": PROMPT + INSTRUCTIONS},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "task_evidence",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": props,
                    "required": list(props),
                    "additionalProperties": False,
                },
            }
        },
    )
    try:
        raw = json.loads(response.output_text)
    except ValueError:
        return {}, "invalid"
    if not isinstance(raw, dict) or any(
        not isinstance(raw.get(key), str) or ("enum" in spec and raw[key] not in spec["enum"])
        for key, spec in props.items()
    ):
        return {}, "invalid"
    kind = raw["kind"]
    if kind in ("task", "teaches"):
        quotes = ["owner", "inputs", "result"]
        if kind == "teaches":
            quotes.append("transformation")
        if not raw["id"] or any(not raw[q].strip() or raw[q] not in sentence.text for q in quotes):
            return raw, "invalid"
    return raw, kind


def task_state(raw, known, previous):
    cid = raw["id"]
    if cid in known:
        return "prior"
    support = previous.get(raw["support"])
    if raw["availability"] == "supplied" and support and support == ("teaches", cid):
        return "supported"
    if raw["availability"] != "missing" or raw["support"]:
        return "unknown"
    # A rejected observation might have supplied the operation. A previously
    # accepted teaching for this operation also contradicts the absence claim.
    if any(k in ("unknown", "invalid") or (k, c) == ("teaches", cid) for k, c in previous.values()):
        return "unknown"
    return "missing"


def advice(status, raw, ru):
    if status == "missing":
        owner, inputs, result = (raw[k] for k in ("owner", "inputs", "result"))
        return (
            f"Укажите, как для «{owner}» по данным «{inputs}» получить «{result}»."
            if ru
            else f"Explain how “{inputs}” determine “{result}” for “{owner}”."
        )
    if status == "ambiguous":
        return (
            "Уточните, для какого объекта и какой результат нужен."
            if ru
            else ("Specify which item and result the instruction asks for.")
        )
    if status == "unknown":
        return (
            "Модель не смогла проверить основание для этого шага."
            if ru
            else ("The observer could not verify the evidence for this step.")
        )
    return ""


def run(cases, calls, historical=False):
    out = {}
    for name, case in cases.items():
        _, sentences = split_source(make_source(name, case["text"], "text"))
        index = LineIndex(case["text"])
        prefix, previous, pending, rows = {}, {}, {}, []
        for s in sentences:
            raw, kind = observe(calls, case, prefix, s)
            readers = {}
            for reader in case["priors"]:
                known = list(case["concepts"]) if reader == "knowledgeable" else []
                if historical and name in ("P01", "P04"):
                    known = known[:1]
                status = task_state(raw, known, previous) if kind == "task" else kind
                if status == "invalid":
                    status = "unknown"
                repair = ""
                if status == "missing":
                    pending[reader, s.id] = raw["id"]
                if kind == "teaches" and pending.get((reader, raw["repairs"])) == raw["id"]:
                    repair = raw["repairs"]
                    del pending[reader, repair]
                readers[reader] = dict(
                    status=status, message=advice(status, raw, case["lang"] == "ru"), repair=repair
                )
            rows.append(
                dict(
                    sentence=s.id,
                    line=index.position(s.span[0])[0],
                    text=s.text,
                    validation=kind,
                    raw=raw,
                    readers=readers,
                )
            )
            prefix[s.id] = s.text
            previous[s.id] = (kind, raw.get("id", ""))
        out[name] = rows
    return out


def ordinary(cases, calls):
    """Run the normal analyzer on the same blind controls, with metered transport."""
    out = {}
    for name, case in cases.items():
        cfg = settings(case, list(case["concepts"]))
        extractor = make_openai_extractor(cfg.llm, client=calls)
        extractor.cache = NoCache()
        extractor.offline_only = False  # Calls enforces replay at the transport.
        result = lint(make_source(name, case["text"], "text"), cfg, extractor, RuleDecider(cfg))
        out[name] = {
            "warnings": format_text([result]),
            "diagnostics": [
                [d.line, d.rule_id, d.message, d.metrics.get("personas", [])]
                for d in result.diagnostics
            ],
        }
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--inputs", type=Path, help="Original public blind controls")
    p.add_argument("--live", action="store_true")
    p.add_argument("--ordinary", action="store_true", help="Show the blind ordinary baseline")
    args = p.parse_args()
    if args.ordinary and not args.inputs:
        p.error("--ordinary requires --inputs")
    if args.inputs:
        cases = json.loads(args.inputs.read_text())
    else:
        cases = json.loads((BASE / "operation-binding/inputs.json").read_text())
        old = json.loads((BASE / "example-ablation/inputs.json").read_text())
        cases.update({k: old[k] for k in ("P01", "P04")})
    calls = Calls(args.live, directory=DATA, budget=0.025, max_calls=140)
    result = ordinary(cases, calls) if args.ordinary else run(cases, calls, not args.inputs)
    print(json.dumps(result, ensure_ascii=False, indent=2))
