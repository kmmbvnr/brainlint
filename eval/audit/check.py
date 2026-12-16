# /// script
# requires-python = ">=3.10"
# dependencies = ["z3-solver==4.15.4.0"]
# ///
"""Bounded consistency checks for selected Brainlint instructions (#481)."""

import argparse
from dataclasses import dataclass
from itertools import product
from pathlib import Path

from z3 import (
    And,
    BoolRef,
    Bools,
    BoolVal,
    Implies,
    Not,
    Or,
    Solver,
    is_true,
    sat,
    unknown,
)


@dataclass(frozen=True)
class Rule:
    name: str
    passage: str
    when: BoolRef
    require: BoolRef


def locate(source, passage):
    start = source.find(passage)
    if start < 0 or source.count(passage) != 1:
        raise ValueError(f"Review missing or ambiguous SKILL.md passage: {passage}")
    line = source.count("\n", 0, start) + 1
    return f"L{line} {' '.join(passage.split())}"


def possible(solver, *conditions):
    result = solver.check(*conditions)
    if result == unknown:
        raise RuntimeError(solver.reason_unknown())
    return result == sat


def audit(title, cases, rules, source, verbose):
    """Fix inputs, leave response choices free. Reduce each conflict by deletion."""
    citations = [locate(source, rule.passage) for rule in rules]
    constraints = [Implies(r.when, r.require) for r in rules]
    triggered, reachable, conflicts = set(), set(), {}
    solver = Solver()
    for label, inputs in cases.items():
        solver.push()
        solver.add(*inputs)
        if not possible(solver):
            raise ValueError(f"Inconsistent fixture: {label}")
        # All guards refer only to inputs fixed by the fixture.
        model = solver.model()
        active = [i for i, r in enumerate(rules) if is_true(model.eval(r.when))]
        triggered.update(active)
        if possible(solver, *constraints):
            reachable.update(active)
        else:
            core = active.copy()
            for i in active:
                if not possible(solver, *(constraints[j] for j in core if j != i)):
                    core.remove(i)
            conflicts.setdefault(tuple(core), []).append(label)
        solver.pop()

    failed = {label for group in conflicts.values() for label in group}
    print(f"{title}: {len(cases) - len(failed)}/{len(cases)} SAT")
    for core, labels in conflicts.items():
        print("  UNSAT", ", ".join(labels))
        for i in core:
            print(f"    {rules[i].name} | {citations[i]}")
    for i, rule in enumerate(rules):
        if verbose or i not in reachable:
            status = (
                "reachable"
                if i in reachable
                else "blocked"
                if i in triggered
                else "untested"
            )
            print(f"  {status} {rule.name} | {citations[i]}")
    if len(triggered) != len(rules):
        raise RuntimeError("Missing guard coverage")
    return failed, {r.name for i, r in enumerate(rules) if i not in reachable}


def output():
    json, failed, pasted, file_edit = Bools("json failed pasted file_edit")
    notice, revision, summary = Bools("notice revision summary")
    separate, array, incomplete = Bools("separate array incomplete")
    retained, partial = Bools("retained partial")
    # Only required roles can fail. Collapse symmetric roles to one notice
    # that names every missing role. Failures are checked before editing.
    cases = {}
    for fmt, outcome in product(
        ("text", "json"),
        (
            "review",
            "reader-missing",
            "listener-missing",
            "both-missing",
            "retained-reader/listener-missing",
            "retained-listener/reader-missing",
            "pasted-edit",
            "file-edit",
        ),
    ):
        cases[f"{fmt}/{outcome}"] = (
            json == (fmt == "json"),
            failed == outcome.endswith("-missing"),
            retained == outcome.startswith("retained-"),
            pasted == (outcome == "pasted-edit"),
            file_edit == (outcome == "file-edit"),
        )
    rules = [
        Rule(
            "missing-role notice",
            "If a required\nreview fails, identify the missing role and report the check as incomplete.",
            failed,
            notice,
        ),
        Rule(
            "stop before editing",
            "If the original review\nis incomplete, report the available findings and stop before editing.",
            failed,
            Not(Or(revision, summary)),
        ),
        Rule(
            "revision after findings",
            "For pasted text, put the revision after the findings.",
            And(pasted, Not(failed)),
            revision,
        ),
        Rule(
            "section summary",
            "For a file edit, update the requested file and summarize changes by section.",
            And(file_edit, Not(failed)),
            summary,
        ),
        Rule(
            "completed array",
            "On success, return an array of objects with string fields `quote`,\n  `reason` and `action`.",
            And(json, Not(failed)),
            And(array, Not(incomplete), Not(notice)),
        ),
        Rule(
            "failure object",
            'If a required review fails, return one object with `status` set to\n  `"incomplete"`, `missing` listing every missing required role, and\n  `partial_findings` containing all findings retained after merging the\n  available reports.',
            And(json, failed),
            And(incomplete, notice, Not(array), partial == retained),
        ),
        Rule(
            "standalone JSON",
            "For a JSON review, send the review result as a standalone JSON value.",
            json,
            Implies(Or(revision, summary), separate),
        ),
        Rule(
            "separate edit",
            "After a successful review, send the findings array before any edits.\n  Deliver the revision or file summary in a separate message afterward.",
            And(json, Not(failed), Or(pasted, file_edit)),
            And(array, separate),
        ),
    ]
    return cases, rules


def merge():
    duplicate, rebutted, speculative, keep = Bools(
        "duplicate rebutted speculative keep"
    )
    cases = {}
    for d, r, s in product((False, True), repeat=3):
        label = "/".join(
            name
            for name, flag in (("duplicate", d), ("rebutted", r), ("speculative", s))
            if flag
        )
        cases[label or "supported"] = (duplicate == d, rebutted == r, speculative == s)
    exceptions = Or(duplicate, rebutted, speculative)
    return cases, [
        Rule(
            "account for omission",
            "For each omission, record which\nretained finding covers it, what evidence in the draft defeats it,\nor why it shows no concrete consequence for this audience.",
            Not(exceptions),
            keep,
        ),
        Rule(
            "drop irrelevant",
            "Drop speculative problems and requests for extra\n  background when no concrete consequence for this audience is shown.",
            speculative,
            Not(keep),
        ),
    ]


def controls():
    narrow, listener = Bools("narrow listener")
    cases = {"full": [Not(narrow)], "reader-only": [narrow]}
    for default, expected in [(BoolVal(True), {"reader-only"}), (Not(narrow), set())]:
        rules = [
            Rule(
                "both roles",
                "delegate to two fresh subagents,\n**Reader** and **Listener**.",
                default,
                listener,
            ),
            Rule(
                "only Reader",
                "explicitly narrower request, run only the relevant role.",
                narrow,
                Not(listener),
            ),
        ]
        yield cases, rules, expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "skill",
        type=Path,
        nargs="?",
        default=Path(__file__).resolve().parents[2] / "SKILL.md",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    source = args.skill.read_text(encoding="utf-8")
    for cases, rules, expected in controls():
        result = audit(
            "control: " + ("forced conflict" if expected else "exception"),
            cases,
            rules,
            source,
            args.verbose,
        )
        if result != (expected, {"only Reader"} if expected else set()):
            raise SystemExit("Control failed")
    for build in (output, merge):
        result = audit(build.__name__, *build(), source, args.verbose)
        if result != (set(), set()):
            raise SystemExit(
                f"Unexpected conflicts or blocked rules in {build.__name__}"
            )


if __name__ == "__main__":
    main()
