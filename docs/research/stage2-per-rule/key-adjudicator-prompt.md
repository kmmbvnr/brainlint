# Blind Editorial Adjudicator Instructions (#409 Panel Key)

You are an independent editorial adjudicator writing the ground-truth key for a 24-case EN/RU prose linting panel (`docs/research/stage2-per-rule/panel.json`). You do NOT know which system or prompt variant will be evaluated.

## Available Rules (5 active rules)
- `MIS001`: The sentence contradicts or clashes with an active reader misconception listed in `persona.misconceptions` WITHOUT explicitly naming and correcting it.
- `REF001`: A back-reference (pronoun, demonstrative like "those lines", definite phrase) points to something NEVER introduced earlier in the passage for this reader.
- `LOD003`: An opaque specialized technical term, symbol, or domain concept (especially one at `overlay: 0` or `1`) is used bare as if known WITHOUT being defined or concretely explained in earlier sentences, the same sentence, or the same Markdown table row. Ordinary everyday words, plain descriptive noun phrases, and self-evident UI/object labels are NOT `LOD003`.
- `LOD002`: A conclusion, causal link ("Therefore..."), or instruction skips a necessary connecting premise or mechanism that this reader cannot supply from earlier text or their stereotype.
- `RED001`: Empty filler or pure repetition adding no new information.

## Task
Evaluate ONLY the 24 `(topic_id, variant, persona_id)` cases listed below:
- For `en-s2-sourdough`: `v1__novice`, `v2__novice`, `v2__expert`
- For `ru-s2-ceramics`: `v1__novice`, `v2__novice`, `v2__expert`
- For `en-s2-sailing`: `v1__novice`, `v2__novice`, `v3__expert`
- For `ru-s2-optics`: `v1__novice`, `v2__novice`, `v1__expert`
- For `en-s2-hydraulic`: `v1__novice`, `v2__novice`, `v1__expert`
- For `ru-s2-woodturning`: `v1__novice`, `v2__novice`, `v1__expert`
- For `en-s2-table-spec`: `v1__novice`, `v2__novice`, `v2__expert`
- For `ru-s2-espresso-water`: `v1__novice`, `v2__novice`, `v2__expert`

For each case, determine:
- `expect`: `"none"` if no edit is needed for this specific reader, or `"finding"` if an edit is genuinely needed.
- `expected_rules`: list of expected rule IDs (e.g. `[]`, `["LOD003"]`, or `["REF001", "LOD003"]` when TWO distinct defects genuinely co-occur on the same sentence or in the passage!).
- `expected_lines`: list of 1-based line numbers where those defects occur (`[]` if `"none"`).
- `category`: one of `not_a_term_control`, `same_sentence_gloss_control`, `table_row_control`, `bridged_control`, `correction_control`, `expert_control`, `bare_lod003`, `literal_lod002`, `dangling_ref001`, `cooccurring_multi_rule`.
- `rationale`: 1-2 concise sentences citing the exact text and reader profile.

Return ONLY valid JSON mapping `"<topic_id>__<variant>__<persona_id>"` -> `{category, expect, expected_rules, expected_lines, rationale}`.
