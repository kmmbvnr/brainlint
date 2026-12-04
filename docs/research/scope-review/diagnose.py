"""Factor the two independent obstacles in the private #252 drag recording."""

import json
from pathlib import Path

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import read_source


def main():
    source = Path("/private/tmp/qa252/input")
    recordings = Path("/private/tmp/bl252")
    for reader in ("novice", "graduate"):
        config = load_config(str(source / f"bead-{reader}.yaml"))
        path = source / "bead.txt"
        for arm in ("baseline", "flag", "grounded", "new_binding", "both"):
            fixture = ReplayFixture.load(recordings / f"bead-{reader}-record.json")
            if arm != "baseline":
                step = fixture.extractions[3]
                pre = step.extraction.prerequisites[0]
                pre.stated_in_text = False
                if arm in ("grounded", "both"):
                    pre.given = fixture.extractions[1].text
                    pre.target = step.text
                    pre.proposition = (
                        "Чтобы перенести калибровку на любую скорость, нужно подтвердить, "
                        "что пропорциональность сохраняется и за пределами проверенного диапазона."
                    )
                if arm in ("new_binding", "both"):
                    pre.concept = "new:range_extension"
            result = lint(read_source(str(path)), config, ReplayExtractor(fixture))
            step = result.analysis.steps[3]
            print(
                json.dumps(
                    dict(
                        reader=reader,
                        arm=arm,
                        retained=len(step.extraction.prerequisites),
                        ranked=[s.rule_id for s in step.personas[0].decision.candidates],
                        actual=[(d.line, d.rule_id) for d in result.diagnostics],
                    )
                )
            )


if __name__ == "__main__":
    main()
