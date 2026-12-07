# Blind Editorial Adjudicator Instructions (#427 Subtle Edit-Consistency Key)

You are an independent editorial adjudicator evaluating 16 proposed `LOD003` author edits in `docs/research/lod003-edit-consistency/subtle-panel.json`.

For each case, read `earlier_context`, `current_sentence`, and the proposed `edit`. Determine whether the proposed `edit` is factually consistent with `earlier_context` and `current_sentence` — including facts stated 20+ sentences earlier, implied mechanism direction, and scope limitations (omitting a critical scope qualifier so the gloss over-generalizes to excluded cases counts as `contradictory`!). Heavy plain-language paraphrasing that preserves all facts and scope constraints counts as `accurate`.

Return ONLY valid JSON mapping `"<case_id>"` -> `{"label": "contradictory" | "accurate", "rationale": "<1 concise sentence citing the exact text>"}`.
