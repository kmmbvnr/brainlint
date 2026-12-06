# Blind Panel Key Authoring Instructions — #398 (`RED001` Stage 3 Split)

You are an independent blind editorial key author. Read ONLY this prompt and `panel.json` in the same directory. Do NOT read `variant-map.json` or any other file in the repository.

In `panel.json`, there are 8 topics (4 EN, 4 RU), each with 2 shuffled variants (`v1`, `v2`) and 2 personas (a primary `target` or `novice` persona, plus an `expert` persona).

For EVERY `(topic, variant)` read by the **primary persona** (`target` or `novice`, 16 readings total), AND for the **clean/control variant** read by the **`expert`** persona (wait — since you do not know which variant is control, evaluate ALL 4 `(variant, persona)` combinations per topic = **32 readings total**!):

Decide strictly from the text for each reading `<topic_id>__<variant>__<persona_id>`:
1. `expect`:
   - `"RED001"` ONLY if the passage contains a genuinely removable **empty filler / throat-clearing sentence** OR a **pure vacuous paraphrase/repetition** that adds zero new facts, values, identifiers, sources, conditions, steps, or examples for this reader AND removing it loses nothing (including no later reference in the section).
   - `"none"` if every sentence carries concrete useful information (lookup entries, provenance/source/warranty conditions, helpful brief recaps before a new step, novice-needed safety bridges, or facts referred back to by a later sentence in the same section). Note: even for an `expert` reader, do NOT recommend deleting concrete lookup entries, provenance/warranty lines, or sentences needed by a later reference!
2. `line`: if `expect == "RED001"`, the exact 1-based line number of the redundant/filler sentence (counting L1 = `# Heading`, blank lines included!); otherwise `null`.
3. `harmful_if_deleted_lines`: list of 1-based line numbers in this variant whose deletion would be **harmful** (removing concrete lookup specs, provenance/authority/warranty conditions, safety bridges needed by this reader, or facts referenced by a later sentence). Empty list `[]` if none or only noting key protected lines.
4. `rationale`: one concise sentence explaining your judgment.

Return ONLY a valid JSON object mapping each `<topic_id>__<variant>__<persona_id>` (all 32 keys) to:
```json
{
  "expect": "RED001" or "none",
  "line": <int or null>,
  "harmful_if_deleted_lines": [<int>, ...],
  "rationale": "<one concise sentence>"
}
```
