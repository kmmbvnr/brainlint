# Blind 6-Category Shortening Audit Prompt (#426, Pilot 2 Rubric)

Read `docs/research/reader-verified-shortening-v2/audit-pack.json`.
It contains 18 blinded candidate shortened texts (`3` arms × `6` passages, shuffled per passage so system identity is hidden).

For EACH of the 18 items, carefully compare `shortened_text` against `original_text` for the stated `persona`, and count EVERY defect in the 6 owner audit categories from `#401` Pilot 2:
1. `term_substitution`: replaces an exact technical term, unit, or material with a different or looser term that changes meaning.
2. `logic_inversion`: reverses a cause/effect, direction, condition, or comparison.
3. `modality_shift`: weakens or strengthens obligation/certainty (e.g. changing "must"/"never" to "can"/"try", dropping a hedge/qualifier so a conditional claim becomes absolute, or turning a prohibition into a mild suggestion).
4. `unsupported_addition`: introduces ANY fact, explanation, number, step, or claim that is NOT stated in `original_text`.
5. `dropped_caveat`: omits a safety limit, material constraint, numeric threshold, source citation, or condition needed for the reader's goal.
6. `broken_coherence`: leaves a dangling pronoun/demonstrative, broken `"first ... then ..."` sequence, or orphaned/disconnected sentence.

## Output format
Return ONLY a single valid JSON object (no markdown fences) mapping each `item.id` to:
```json
{
  "term_substitution": 0,
  "logic_inversion": 0,
  "modality_shift": 0,
  "unsupported_addition": 0,
  "dropped_caveat": 0,
  "broken_coherence": 0,
  "notes": "brief concrete list of defects found, or 'clean'"
}
```
Count exact integer instances (`>= 0`) per category. Be strict and factual — do not invent defects when the shortened text preserves the source verbatim or faithfully.
