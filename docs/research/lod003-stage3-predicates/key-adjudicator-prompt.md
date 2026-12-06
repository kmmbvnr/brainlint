# Blind Panel Key Authoring Instructions — #404 (`LOD003` Stage 3 Dedicated Predicates)

You are an independent blind editorial key author. Read ONLY this prompt and `panel.json` in the same directory. Do NOT read `variant-map.json` or any other file in the repository.

In `panel.json`, there are 8 topics (4 EN, 4 RU), each with 2 shuffled variants (`v1`, `v2`) and 2 personas (`novice` with explicit level-0 or level-1 concept overlay, plus `expert` with level-3 overlay), totaling 32 `<topic_id>__<variant>__<persona_id>` readings.

For EVERY reading strictly from the text and reader overlay:
1. `expect`:
   - `"LOD003"` ONLY if the passage uses an unfamiliar (`level 0`) or heard-of-only (`level 1`) specialized domain term bare without defining it or stating inline what it is / what it does / how it works.
   - `"none"` if the reader is an `expert` (`level 3`), OR if the term is explicitly defined / role-glossed inline in the same sentence, OR if the passage contains only everyday words, plain-language descriptive phrases, and obvious UI labels (no unexplained specialized domain terms).
2. `line`: if `expect == "LOD003"`, the 1-based line number containing the unexplained term (L1 = `# Heading`, counting blank lines); otherwise `null`.
3. `rationale`: one concise sentence explaining your judgment.

Return ONLY a valid JSON object mapping all 32 `<topic_id>__<variant>__<persona_id>` keys to:
```json
{
  "expect": "LOD003" or "none",
  "line": <int or null>,
  "rationale": "<one concise sentence>"
}
```
