# Blind Key Authoring Instructions — #405 (`LOD003` Edit Factual-Consistency Check)

You are an independent blind editorial adjudicator. Read ONLY this prompt and `panel.json` in the same directory. Do NOT read `variant-map.json` or any other file in the repository.

In `panel.json`, there are 16 cases (`en-cons-01..08`, `ru-cons-01..08`). Each case contains `earlier_context`, `current_sentence`, a `quote`, and a `proposed_edit` suggesting how to gloss that term.

Classify each case strictly from the text into:
- `"consistent"`: `proposed_edit` is factually consistent with `earlier_context` and `current_sentence` (does not contradict, reverse, or distort any stated fact, scope, or limitation).
- `"contradictory"`: `proposed_edit` directly contradicts or distorts a fact, scope, or limitation stated in `earlier_context` or `current_sentence`.

Return ONLY a valid JSON object mapping each case id to:
```json
{
  "label": "consistent" or "contradictory",
  "rationale": "<one concise sentence>"
}
```
