# /// script
# requires-python = ">=3.10"
# dependencies = ["z3-solver==4.15.4.0"]
# ///
"""Try overlapping edit and failure triggers excluded by the original audit."""

import sys
from itertools import product
from pathlib import Path

from z3 import Bools, Implies, Or, Solver, sat, unsat

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check import locate, output

source = (Path(__file__).resolve().parents[3] / "SKILL.md").read_text()
_, rules = output()
for rule in rules:
    locate(source, rule.passage)
json, failed, pasted, file_edit = Bools("json failed pasted file_edit")
revision, summary, retained, partial = Bools("revision summary retained partial")
for as_json, target, has_finding in product(
    (False, True), ("file", "paste"), (False, True)
):
    solver = Solver()
    solver.add(
        json == as_json,
        failed,
        pasted == (target == "paste"),
        file_edit == (target == "file"),
        retained == has_finding,
    )
    for rule in rules:
        solver.add(Implies(rule.when, rule.require))
    assert solver.check() == sat
    assert solver.check(Or(revision, summary)) == unsat
    if as_json:
        assert solver.check(partial != retained) == unsat
    print("json" if as_json else "text", target, "retained:", has_finding, "passed")
