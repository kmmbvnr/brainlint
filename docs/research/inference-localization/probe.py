"""Run the frozen prefix probe, or reconstruct its observations without a key."""

import argparse
import json
from pathlib import Path

import yaml
from replay import cases

from scripts.measurement_extraction import Calls

PROMPT = """Read only the supplied profile and prefix. Evaluate the final sentence for this reader.
Does making its prediction, decision or quantitative conclusion require an unstated relationship?
Distinguish recognizing its terms from knowing the rule connecting the evidence to the outcome.
Use the exact participants, direction, conditions and units. A question or an instruction to
observe need not already supply its answer. Keep an instructive demonstration and rhetorical
question intact. Return missing only if the reader needs a specific additional relationship to
reach the current outcome. For missing, quote a continuous exact earlier observation or given
and the current target, and state the minimal usable relation in the passage language. Return
supplied if the required rule is already stated in the prefix, prior if covered by the reader's
declared expertise, otherwise none when no such inference is required. A rule for a different
object does not supply this one. For non-missing judgments leave other fields empty."""
FIELDS = {
    "status": {"type": "string", "enum": ["missing", "supplied", "prior", "none"]},
    "target": {"type": "string"},
    "given": {"type": "string"},
    "relation": {"type": "string"},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--originals", type=Path, default=Path("/private/tmp/bl246"))
    parser.add_argument("--transfer", type=Path, default=Path("/private/tmp/qa249/public"))
    args = parser.parse_args()
    meter = Calls(args.live, directory=args.directory, budget=0.05, max_calls=90)
    outputs = {}
    for key, src, cfg, _ in cases(args.originals, args.transfer):
        settings = yaml.safe_load(cfg.read_text())
        p = settings["personas"][0]
        profile = dict(
            description=p["stereotype"],
            goal=p["goal"],
            declared_levels={str(settings["concepts"][k]): v for k, v in p["overlay"].items()},
        )
        sentences = src.read_text().splitlines()
        assert all(sentences)
        outputs[key] = []
        for i, current in enumerate(sentences):
            payload = dict(reader=profile, earlier=sentences[:i], current=current)
            try:
                response = meter.create(
                    model="gpt-6-luna",
                    reasoning={"effort": "none"},
                    store=False,
                    service_tier="default",
                    input=[
                        {"role": "system", "content": PROMPT},
                        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                    ],
                    text={
                        "format": {
                            "type": "json_schema",
                            "name": "prefix_relation",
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
                result = json.loads(response.output_text)
                if result["status"] == "missing" and not (
                    result["target"].strip()
                    and result["target"] in current
                    and result["given"].strip()
                    and any(result["given"] in s for s in sentences[:i])
                    and result["relation"].strip()
                ):
                    result = {"status": "unavailable", "cause": "unlocated evidence"}
            except (ValueError, KeyError) as exc:
                result = {"status": "unavailable", "cause": type(exc).__name__}
            outputs[key].append(result)
        print(key, len(outputs[key]), flush=True)
        (args.directory / "observations.json").write_text(
            json.dumps(outputs, ensure_ascii=False, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
