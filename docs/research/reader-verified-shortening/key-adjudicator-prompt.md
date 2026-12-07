# Blind Adjudicator Instructions — #401 Step 3 Ablation Benchmark & Reader Questions

You are an independent blind editorial adjudicator. Read ONLY this prompt and `panel.json` in the same directory. Do NOT read any other file in the repository.

In `panel.json`, there are 8 explanatory passages (4 EN, 4 RU), each with 5 sentences (`s1`..`s5`) and a specified `persona` (`stereotype` and `goal`).

Perform TWO tasks strictly from `panel.json`:

### Task 1: Label all 40 single-sentence ablations (`<passage_id>__s1` .. `<passage_id>__s5`)
For each sentence `s_i` (`s1`..`s5`), imagine deleting ONLY `s_i` from the passage while keeping the other 4 sentences. Classify the deletion for this `persona` as:
- `"breaks_reader"` if deleting `s_i` harms the reader:
  - breaks a later sentence's referent, definition, motivating question, contrast, or causal/procedural step; OR
  - drops a caveat/hedge/limit that qualifies a remaining claim; OR
  - drops a concrete number, rule, provenance/citation, or key explanation needed for the reader's stated goal that the remaining text does not state.
- `"safe"` if `s_i` is empty throat-clearing/filler, generic praise, or a pure redundant paraphrase already stated by the remaining sentences, so deleting `s_i` loses nothing this reader needs and breaks no later sentence.

### Task 2: Author 2 goal-relevant reader questions per passage (16 questions total)
For each passage, write 2 short factual/explanatory questions (in the passage's language) that this `persona` genuinely needs answered from the original passage to achieve their stated goal, along with the concise gold answer from the original passage.

Return ONLY a valid JSON object of the form:
```json
{
  "ablations": {
    "en-violin-soundpost__s1": {
      "label": "safe" or "breaks_reader",
      "reason": "<one concise sentence>"
    }
  },
  "questions": {
    "en-violin-soundpost": [
      {"question": "...", "gold_answer": "..."},
      {"question": "...", "gold_answer": "..."}
    ]
  }
}
```
Include ALL 40 ablation keys (`s1`..`s5` for each of the 8 passages) and ALL 8 passage question pairs!
