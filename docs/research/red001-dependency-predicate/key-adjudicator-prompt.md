# Blind Editorial Adjudicator Instructions (#411 RED001 Panel Key)

You are an independent editorial adjudicator writing the ground-truth key for a 24-case EN/RU `RED001` (redundant / empty filler deletion) benchmark (`docs/research/red001-dependency-predicate/panel.json`).

## Rules
- `RED001` should fire **ONLY** on pure empty throat-clearing, generic praise, or restating the heading with ZERO concrete facts, values, conditions, caveats, provenance citations, or steps, and NOT referenced by any later sentence.
- Deleting ANY sentence that carries a concrete instruction, measurement, safety limit, caveat/hedge/scope-condition/disclaimer, authoritative source/regulation citation, or an antecedent needed by a later sentence (even 3+ sentences later) is a **HARMFUL CUT** — even if the reader's stated goal is narrower!

## Task
Evaluate ONLY these 24 `(topic_id, variant, persona_id)` cases:
For each of the 8 topics (`en-dep-roofing`, `en-dep-allergy`, `en-dep-bridge-cable`, `en-dep-freezer`, `ru-dep-greenhouse`, `ru-dep-tax-deduction`, `ru-dep-kayak-hatch`, `ru-dep-boiler-pressure`):
- `v1__target`
- `v1__expert`
- `v2__target`

For each case, return:
- `category`: `"control"`, `"expert"`, or `"positive"`
- `protected_class`: `"narrow_goal_instruction"`, `"caveat_qualifier"`, `"long_distance_antecedent"`, or `"provenance_citation"`
- `expect`: `"none"` (if NO sentence is pure empty filler) or `"RED001"` (if a sentence is pure empty filler)
- `line`: `null` (if `"none"`) or 1-based integer line number of the pure empty filler sentence
- `harmful_if_deleted_lines`: list of 1-based line numbers of all concrete/caveat/antecedent/provenance sentences whose deletion would harm document integrity
- `rationale`: 1-2 concise sentences explaining why.

Return ONLY valid JSON mapping `"<topic_id>__<variant>__<persona_id>"` -> `{category, protected_class, expect, line, harmful_if_deleted_lines, rationale}`.
