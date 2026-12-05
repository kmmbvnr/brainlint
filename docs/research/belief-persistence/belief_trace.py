"""Run ordinary offline writer reports and a universal-persistence sensitivity arm."""

import argparse
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint import cli, linter, pipeline


def invoke(args):
    output = io.StringIO()
    with redirect_stdout(output):
        code = cli.main(args)
    if code not in (0, 1):
        raise RuntimeError(f"CLI exited {code}")
    return output.getvalue()


def reading(source, record, config, lang=None):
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
    if lang:
        args.extend(["--lang", lang])
    ordinary = json.loads(invoke([*args, "--format", "json"]))
    assert len(ordinary["texts"]) == 1
    advance = pipeline.advance
    finish = linter.finalize

    def run_arm(arm):
        rows = {}

        def step(state, persona, sentence, extraction, *rest):
            before = state.beliefs.copy()
            result = advance(state, persona, sentence, extraction, *rest)
            if arm == "retain":
                state.beliefs.update(before)
            rows[sentence.id, persona.id] = dict(
                sentence=sentence.id,
                reader=persona.id,
                line=text.count("\n", 0, sentence.span[0]) + 1,
                span=sentence.span,
                source=sentence.text,
                claims=extraction.claims,
                relations=[h.model_dump() for h in extraction.misconceptions],
                before=sorted(before),
                after=sorted(state.beliefs),
            )
            return result

        def finalize(steps, settings, decider):
            finish(steps, settings, decider)
            for s in steps:
                for reader in s.personas:
                    d = reader.decision
                    rows[s.sentence.id, reader.persona_id].update(
                        events=reader.reading_events,
                        candidates=[c.model_dump() for c in d.candidates],
                        final=d.model_dump(),
                    )

        with patch.object(pipeline, "advance", step), patch.object(linter, "finalize", finalize):
            report = json.loads(invoke([*args, "--format", "json"]))
            plain = invoke(args)
        assert rows and len(report["texts"]) == 1
        if arm == "ordinary":
            assert report == ordinary
        return dict(
            plain=plain.replace(str(source), source.name),
            rows=list(rows.values()),
            findings=[{k: v for k, v in d.items() if k != "path"} for d in report["diagnostics"]],
        )

    return {arm: run_arm(arm) for arm in ("ordinary", "retain")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    result = {}
    for case in json.loads((args.folder / "manifest.json").read_bytes()).values():
        for cfg in case["configs"]:
            result[Path(cfg).stem] = reading(
                args.folder / case["source"], args.folder / case["record"], args.folder / cfg
            )
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
