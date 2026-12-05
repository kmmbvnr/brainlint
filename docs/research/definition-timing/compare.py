"""Compare shipped CLI advice with a timing proposal, using the same recorded observations."""

import argparse
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint import cli, linter


def run(source, config, fixture):
    args = [
        "check",
        str(source),
        "--config",
        str(config),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--format",
        "json",
    ]
    text = source.read_text()

    def invoke():
        output = io.StringIO()
        with redirect_stdout(output):
            status = cli.main(args)
        assert status in (0, 1)
        return json.loads(output.getvalue())

    ordinary = invoke()
    assert len(ordinary["texts"]) == 1
    finish = linter.finalize
    opportunities = []

    def capture(steps, settings, decider):
        finish(steps, settings, decider)
        positions = {s.sentence.id: i for i, s in enumerate(steps)}

        def line(step):
            return 1 + text.count("\n", 0, step.sentence.span[0])

        for i, step in enumerate(steps):
            for reader in step.personas:
                decision = reader.decision
                related = decision.withdrawn.get("LOD003", [])
                if not related or any(positions[sid] <= i for sid in related):
                    continue
                warning = next(s for s in decision.candidates if s.rule_id == "LOD003")
                # Restrict the proposal to an isolated named term, a later definition
                # and an instruction event that uses it. Leave ranking to its own study.
                eligible = (
                    len(decision.candidates) == 1
                    and len(warning.concepts) == 1
                    and any(
                        e["kind"] == "instruction" and warning.object_id in e["concepts"]
                        for e in reader.reading_events
                    )
                    and any(
                        r.concept == warning.object_id and r.named and r.span
                        for r in step.extraction.used
                    )
                )
                later = steps[positions[related[-1]]]
                message = None
                if eligible:
                    if settings.lang == "ru":
                        message = (
                            f"Перенесите определение «{warning.quote}» из строки {line(later)} "
                            f"перед действием в строке {line(step)}."
                        )
                    else:
                        message = (
                            f"Move the definition of “{warning.quote}” from line {line(later)} "
                            f"before the action on line {line(step)}."
                        )
                opportunities.append(
                    dict(
                        reader=reader.persona_id,
                        first_line=line(step),
                        first_span=step.sentence.span,
                        first=step.sentence.text,
                        role=step.extraction.role,
                        repair_line=line(later),
                        repair=later.sentence.text,
                        repair_span=later.sentence.span,
                        proposed=message,
                    )
                )

    with patch.object(linter, "finalize", capture):
        assert invoke() == ordinary
    return dict(
        findings=[{k: v for k, v in d.items() if k != "path"} for d in ordinary["diagnostics"]],
        opportunities=opportunities,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    result = {}
    manifest = json.loads((args.folder / "manifest.json").read_bytes())
    for case in manifest.values():
        for cfg in case.get("configs") or [case["config"]]:
            key = f"{Path(case['source']).stem}/{Path(cfg).stem}"
            result[key] = run(
                args.folder / case["source"], args.folder / cfg, args.folder / case["record"]
            )
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
