"""Offline #137 implementation study. All measurement annotations are supplied by hand."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Measurement:
    population: str
    outcome: str
    criterion: str


@dataclass(frozen=True)
class Step:
    text: str
    # A performed check supplies no result until the source explicitly reports one.
    passed: Measurement | None = None
    requires: Measurement | None = None


def read(steps):
    observations = {}
    pending = {}
    history = []
    offset = 0
    for line, step in enumerate(steps, 1):
        source = (line, offset, offset + len(step.text))
        offset += len(step.text) + 1
        if step.passed:
            observations[step.passed] = source
            for gap in pending.pop(step.passed, []):
                history.append(("repair", source, gap, step.passed))
        if step.requires:
            evidence = observations.get(step.requires)
            history.append(("connection" if evidence else "gap", source, evidence, step.requires))
            if evidence is None:
                pending.setdefault(step.requires, []).append(source)
    return history


def variants(setup, conclusion, check, result, other_population):
    return {
        "missing": [setup, conclusion],
        "performed only": [setup, check, conclusion],
        "observed success": [setup, result, conclusion],
        "narrower population": [setup, other_population, conclusion],
        "late success": [setup, conclusion, result],
    }


if __name__ == "__main__":
    for population, outcome, criterion, setup, claim, test, success, subset in [
        (
            "each generated app",
            "exported file",
            "matches request",
            "Every process reached its login screen.",
            "Each export produces the requested file.",
            "We ran the export and checked the files.",
            "Every exported file matched the request.",
            "One exported file matched its request.",
        ),
        (
            "every pump",
            "outlet pressure",
            "meets specification",
            "Each pump powered on.",
            "Therefore every pump delivers the specified pressure.",
            "We tested the outlet pressure.",
            "Every outlet reading met the specified pressure.",
            "The first outlet reading met the specified pressure.",
        ),
    ]:
        required = Measurement(population, outcome, criterion)
        cases = variants(
            Step(setup),
            Step(claim, requires=required),
            Step(test),
            Step(success, passed=required),
            Step(subset, passed=Measurement("one unit", outcome, criterion)),
        )
        expected = {
            "missing": ["gap"],
            "performed only": ["gap"],
            "observed success": ["connection"],
            "narrower population": ["gap"],
            "late success": ["gap", "repair"],
        }
        for name, steps in cases.items():
            events = read(steps)
            assert [event[0] for event in events] == expected[name]
            if name == "late success":
                assert events[1][2] == events[0][1]
            print(outcome, name, [(kind, src[0], ref and ref[0]) for kind, src, ref, _ in events])
