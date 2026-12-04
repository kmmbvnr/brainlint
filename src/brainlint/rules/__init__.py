"""Built-in rules. Importing this package fills the registry."""

from __future__ import annotations

from brainlint.diagnostics import Severity
from brainlint.rules.registry import REGISTRY, Rule, all_rules, register

WARN = Severity.WARNING

# Reserved ids (docs/CONCEPT.md, Interface D8, D9 and D21); each issue that implements a rule
# replaces its entry with a real check.
for _rule in (
    Rule("LOD001", "overload", WARN, "Too many new or not-yet-integrated elements in one step"),
    Rule("LOD002", "missing-bridge", WARN, "Needs a prerequisite or inference the text skips"),
    Rule("LOD003", "undefined-term", WARN, "Uses an unfamiliar term as if it were known"),
    Rule("MEM001", "cold-reference", WARN, "Reuses a concept that has likely gone cold"),
    Rule("RED001", "redundant", WARN, "Adds nothing new"),
    Rule("RED002", "off-goal", WARN, "Off the reading goal"),
    Rule("MIS001", "misconception-clash", WARN, "Contradicts a belief without addressing it"),
    Rule("QUD001", "unmotivated", WARN, "Answers a question not raised yet"),
    Rule("QUD002", "unanswered-question", WARN, "Raises a question the section never answers"),
    Rule("QUD003", "open-question-overload", WARN, "More open questions than a reader can hold"),
    Rule("REF001", "dangling-reference", WARN, "Refers to something the text never introduced"),
):
    register(_rule)

__all__ = ["REGISTRY", "Rule", "all_rules", "register"]
