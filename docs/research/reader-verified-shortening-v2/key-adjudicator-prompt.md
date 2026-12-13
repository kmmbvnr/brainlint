# Blind Ablation Key & Reader-Question Adjudicator Prompt (#426)

Read `docs/research/reader-verified-shortening-v2/panel.json`.
There are 6 fresh explanatory passages (3 EN, 3 RU), each with 8 sentences (`s1`..`s8`), totaling 48 single-sentence ablations.

## Task 1: Label all 48 single-sentence ablations
For each passage and each sentence `s1`..`s8`, assume ONLY that single sentence is deleted from the passage while the heading and the other 7 sentences stay intact.
Decide for the passage's stated reader (`persona.stereotype`, `persona.goal`):
- `breaks_reader`: deleting this sentence breaks a later sentence (dangling referent, missing motivating question, broken `"first ... then ..."` sequence step), removes a caveat/hedge that qualifies or limits a remaining claim, OR removes a concrete fact, quantitative rule, condition, or provenance citation needed for the reader's goal that the remaining text does not state.
- `safe`: deleting this sentence is harmless for this reader's goal (empty filler, throat-clearing, or an optional background/aesthetic aside whose removal breaks no later sentence and loses no needed caveat, fact, number, or citation).

Assign a short `class` for each ablation from:
`motivating_question`, `sequence_step`, `caveat`, `final_provenance_or_rule`, `other_essential`, `safe_filler_or_aside`.

## Task 2: Author 3 goal-relevant reader questions per passage (18 total)
For each passage, write 3 concrete questions that this reader needs answered from the passage (covering: (a) core sequence/mechanism, (b) caveat/limit, (c) quantitative rule or provenance citation), plus a concise gold answer grounded strictly in the original passage. Write questions/answers in the passage's language.

## Output format
Return ONLY a single valid JSON object (no markdown fences) with keys:
- `ablations`: object mapping `<passage_id>__<sentence_id>` -> `{"label": "breaks_reader"|"safe", "class": "...", "note": "short reason"}`
- `questions`: array of 18 objects `{"id": "<passage_id>__q1", "passage_id": "...", "question": "...", "gold_answer": "..."}`
