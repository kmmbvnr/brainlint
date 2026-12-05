"""Research-only mastery transitions. Use existing CLI observations verbatim."""

import io
import json
import re
from contextlib import redirect_stdout
from unittest.mock import patch

from brainlint import pipeline
from brainlint.cli import main
from brainlint.models import Mastery, Role

CUT = re.compile(r"[;.!?\n]|\s+[—–]\s+(?=but\b|но\b)", re.I)
RULE = re.compile(
    r"[=×÷]|\b(?:if|when|whenever|per|each|equals?|multipl\w*|divid\w*|"
    r"subtract\w*|add(?:s|ed|ing)?|difference|sum|ratio|"
    r"если|когда|кажд\w*|равн\w*|умнож\w*|дели\w*|выч\w*|слож\w*|разност\w*|сумм\w*)\b",
    re.I,
)


def bound_operations(sentence, extraction):
    if (
        extraction.role not in (Role.EXAMPLE, Role.MECHANISM, Role.DEFINITION)
        or not extraction.claims
    ):
        return set()
    start = 0
    result = set()
    refs = [*extraction.used, *extraction.introduced]
    for end in [*(m.start() for m in CUT.finditer(sentence.text)), len(sentence.text)]:
        clause = sentence.text[start:end]
        ids = {
            r.concept
            for r in refs
            if r.span
            and sentence.span[0] + start <= r.span[0]
            and r.span[1] <= sentence.span[0] + end
            and r.surface in clause
        }
        if len(ids) == 1 and RULE.search(clause):
            result.update(ids)
        start = end + 1
    return result


def evaluate(flags, arm):
    if arm not in ("shipped", "remove", "bound"):
        raise ValueError(arm)
    trace = []
    ordinary = pipeline.advance

    def transition(state, persona, sentence, extraction, clock, number, names=None):
        before = {k: int(x.level) for k, x in state.concepts.items()}
        current = extraction
        if arm != "shipped" and extraction.role == Role.EXAMPLE:
            current = extraction.model_copy(update={"role": Role.MECHANISM})
        exposures = ordinary(state, persona, sentence, current, clock, number, names)
        state.previous_role = extraction.role
        bound = bound_operations(sentence, extraction) if arm == "bound" else set()
        for cid in bound:
            x = state.concepts[cid]
            if x.level < Mastery.OPERATIONAL:
                if not x.taught:
                    x.mentions = [clock]
                x.taught = True
                x.level = Mastery.OPERATIONAL
                x.operational_at = sentence
        trace.append(
            {
                "reader": persona.id,
                "sentence": sentence.id,
                "line_text": sentence.text,
                "before": before,
                "after": {k: int(x.level) for k, x in state.concepts.items()},
                "bound": sorted(bound),
            }
        )
        return exposures

    def cli():
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(flags)
        if code not in (0, 1):
            raise RuntimeError(code)
        return json.loads(buf.getvalue())

    with patch.object(pipeline, "advance", transition):
        report = cli()
    if arm == "shipped" and report != cli():
        raise RuntimeError("instrumentation changed ordinary report")
    return {
        "diagnostics": report["diagnostics"],
        "summary": report["texts"][0]["summary"],
        "steps": trace,
    }
