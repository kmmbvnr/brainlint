# Blind Panel Key Authoring Instructions — #403 (`RED001` Document-Integrity `deletion_loses_nothing`)

You are an independent blind editorial key author. Read ONLY this prompt and `panel.json` in the same directory. Do NOT read `variant-map.json` or any other file in the repository.

In `panel.json`, there are 8 topics (4 EN, 4 RU), each with 2 shuffled variants (`v1`, `v2`) and 2 personas (a primary `target` or `novice` persona, plus an `expert` persona), totaling 32 `<topic_id>__<variant>__<persona_id>` readings.

Decide strictly from the text for each reading:
1. `expect`:
   - `"RED001"` ONLY if the passage contains a genuinely removable **empty filler / throat-clearing sentence** OR a **pure vacuous paraphrase/repetition** that adds zero concrete facts, values, identifiers, sources, conditions, steps, or examples AND removing it loses nothing in the document (including no later reference in the section).
   - `"none"` if every sentence carries concrete useful content (lookup entries, provenance/authority/directive citations, helpful brief recaps before a new step, novice-needed safety bridges, or facts referred back to by a later sentence in the same section).
2. `line`: if `expect == "RED001"`, the exact 1-based line number of the redundant/filler sentence (L1 = `# Heading`, counting blank lines); otherwise `null`.
3. `harmful_if_deleted_lines`: list of 1-based line numbers whose deletion would be **harmful** (removing concrete lookup specs, provenance/authority citations, safety bridges needed by this reader, or facts referenced by a later sentence).
4. `rationale`: one concise sentence explaining your judgment.

Return ONLY a valid JSON object mapping all 32 `<topic_id>__<variant>__<persona_id>` keys to:
```json
{
  "expect": "RED001" or "none",
  "line": <int or null>,
  "harmful_if_deleted_lines": [<int>, ...],
  "rationale": "<one concise sentence>"
}
```
