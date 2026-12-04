"""Rule registry (as Airlint's).

A rule can run in the per-persona decider or provide a diagnostic check over the analysis.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from brainlint.diagnostics import Diagnostic, Severity
from brainlint.rules.decider import PRIORITY

if TYPE_CHECKING:
    from brainlint.linter import LintContext

CheckFn = Callable[["LintContext"], Iterable[Diagnostic]]


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    name: str
    default_severity: Severity
    summary: str
    check: CheckFn | None = field(default=None, compare=False)

    @property
    def implemented(self) -> bool:
        return self.check is not None or self.id in (*PRIORITY, "QUD002", "QUD003", "RED002")


REGISTRY: dict[str, Rule] = {}


def register(rule: Rule, *, replace: bool = False) -> Rule:
    if rule.id in REGISTRY and not replace:
        raise ValueError(f"rule {rule.id} is already registered")
    REGISTRY[rule.id] = rule
    return rule


def all_rules() -> list[Rule]:
    return [REGISTRY[k] for k in sorted(REGISTRY)]
