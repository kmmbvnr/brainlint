# /// script
# requires-python = ">=3.10"
# dependencies = ["z3-solver==4.15.4.0"]
# ///
"""Try overlapping edit and failure triggers excluded by the original audit."""

import sys
from itertools import product
from pathlib import Path

from z3 import Bools, Implies, Solver, sat

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check import locate, output

source = (Path(__file__).resolve().parents[3] / "SKILL.md").read_text()
_, rules = output()
for rule in rules:
    locate(source, rule.passage)
json, failed, pasted, file_edit, array = Bools("json failed pasted file_edit array")

for mode, target in product(("literal", "success-only"), ("file", "paste")):
    solver = Solver()
    solver.add(
        json, failed, pasted == (target == "paste"), file_edit == (target == "file")
    )
    for rule in rules:
        guard = rule.when
        if mode == "success-only" and rule.name in {
            "separate edit",
            "revision after findings",
            "section summary",
        }:
            guard = guard & ~failed
        solver.add(Implies(guard, rule.require))
    result = solver.check()
    print(mode, target, "failed required review + requested edit:", result)
    assert (result == sat) == (mode == "success-only")
