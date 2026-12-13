# Blind Warning Utility Adjudicator Prompt (#424, #390 Protocol)

You are an independent blind adjudicator evaluating diagnostics emitted by a reader-comprehension prose linter on real technical documents (EN and RU).
System identity has been completely stripped and all warnings have been shuffled.

## Strict Blindness Rule
- Read **ONLY** the assigned batch JSON file (`blind-warnings-batch1.json` or `blind-warnings-batch2.json`) and this prompt file.
- Do **NOT** read `blind-warnings-unblind.json`, `results.json`, `qa/`, `docs/`, or any other repository file.

## Editorial Utility Rubric (#390 Protocol)
For **every** row in `rows`, read the `reader` profile (`stereotype`, `goal`, `misconceptions`), the `context_before`, the `flagged_line`, the `lookahead_2_lines`, and the emitted `rule_id`, `quote`, and `warning_text`.

Assign **EXACTLY ONE** `utility` label:
1. **`helpful`**: The flagged issue is a genuine comprehension obstacle, unaddressed misconception, dangling reference, missing causal bridge, or true empty filler for THIS specific reader at this point in the text (not already defined earlier, in the same sentence, in the same table row, or in the immediate 2-line lookahead), AND complying with the suggested edit genuinely helps the target reader follow the document without distorting facts.
2. **`unnecessary`**: The warning is low-value noise, stylistic nitpick, redundant (the term/step is already explained in context or trivial for this reader's background), or a false positive, **though** complying with the edit would not actively mislead or break the document.
3. **`harmful`**: Complying with the suggested edit would actively make the document worse — e.g., introducing a factual error or contradiction against the document, misleading the reader, deleting essential concrete information/steps/caveats, or breaking document structure.

## Output Format
Return **ONLY** a single valid JSON object (no markdown fences, no prose outside JSON) mapping each `row_id` (e.g. `"W001"`) to:
```json
{
  "utility": "helpful" | "unnecessary" | "harmful",
  "note": "concise 1-sentence justification grounded strictly in the excerpt and reader profile"
}
```
Every `row_id` in the input batch MUST appear in the output JSON.
