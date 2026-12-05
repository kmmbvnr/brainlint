"""Capture sentence decisions on either side of the normal CLI postpass."""

import argparse
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint import cli, linter
from brainlint.rules.decider import RuleDecider


def check(args):
    output = io.StringIO()
    with redirect_stdout(output):
        status = cli.main(args)
    if status not in (0, 1):
        raise RuntimeError(output.getvalue())
    return output.getvalue()


def snapshot(decision):
    return dict(
        candidates=[s.model_dump() for s in decision.candidates],
        **decision.model_dump(),
    )


def trace(source, record, config, *, events=False):
    text = source.read_text()
    args = [
        "check",
        str(source),
        "--config",
        str(config),
        "--backend",
        "replay",
        "--fixtures",
        str(record),
    ]
    plain = check(args)
    report = json.loads(check([*args, "--format", "json"]))
    assert len(report["texts"]) == 1
    rows = []
    before = {}
    decide = RuleDecider.decide
    finish = linter.finalize

    def capture(decider, sentence, extraction, persona, state):
        decision = decide(decider, sentence, extraction, persona, state)
        before[sentence.id, persona.id] = dict(
            prefix=snapshot(decision),
            premise_levels=[int(state.premise_level(p)) for p in extraction.prerequisites],
            term_levels={cid: int(state.level(cid)) for cid in extraction.concept_ids()},
        )
        return decision

    def finalize(steps, settings, decider):
        finish(steps, settings, decider)
        for step in steps:
            sentence = step.sentence
            for reader in step.personas:
                rows.append(
                    dict(
                        reader=reader.persona_id,
                        sentence=sentence.id,
                        span=sentence.span,
                        line=1 + text.count("\n", 0, sentence.span[0]),
                        source=sentence.text,
                        extraction=step.extraction.model_dump(),
                        load=reader.load,
                        ceiling=reader.load_ceiling,
                        final=snapshot(reader.decision),
                        **({"events": reader.reading_events} if events else {}),
                        **before[sentence.id, reader.persona_id],
                    )
                )

    with patch.object(RuleDecider, "decide", capture), patch.object(linter, "finalize", finalize):
        observed = json.loads(check([*args, "--format", "json"]))
    assert observed == report and len(rows) == len(before) > 0
    return {
        "plain": plain.replace(str(source), source.name),
        "findings": [{k: v for k, v in d.items() if k != "path"} for d in report["diagnostics"]],
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--events", action="store_true", help="include the independent reader-history event stream"
    )
    args = parser.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    result = {}
    for case in json.loads((args.folder / "manifest.json").read_bytes()).values():
        for config in case.get("configs") or [case["config"]]:
            key = Path(config).stem
            if key in result:
                key = Path(case["source"]).stem + "-" + key
            result[key] = trace(
                args.folder / case["source"],
                args.folder / case["record"],
                args.folder / config,
                events=args.events,
            )
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
