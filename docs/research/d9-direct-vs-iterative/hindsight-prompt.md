# Blind Hindsight / Reading-Order Adjudicator Prompt (#424)

You are an independent blind adjudicator inspecting QA-annotated comprehension marks from real technical documents (`docs/research/d9-direct-vs-iterative/hindsight-pack.json`).
Each item represents a mark that was caught by ONE linter architecture and missed by another (system identity is completely hidden).

## Strict Blindness Rule
- Read **ONLY** `docs/research/d9-direct-vs-iterative/hindsight-pack.json` and this prompt file.
- Do **NOT** read `hindsight-unblind.json`, `results.json`, or any other file.

## Classification Task
For EACH item (`H01`..`Hxx`), inspect `mark_line`, `rule`, `mark_note`, `reader`, and `full_numbered_document`:
Determine whether the mark's difficulty at `mark_line` is subject to a **hindsight / reading-order effect**:
- **`hindsight_explained_later`**: The unfamiliar term, concept, or causal bridge missing at `mark_line` **IS explicitly defined, explained, or resolved LATER in the document** (strictly AFTER `mark_line + 2`, i.e., beyond the immediate 2-line cataphora lookahead). Because a reader/model seeing the full document at once already knows the later explanation, it can easily underestimate how opaque `mark_line` is on first reading from top to bottom.
- **`not_hindsight_other`**: The unfamiliar term, concept, or causal bridge missing at `mark_line` is **NOT** explained later in the document (or is already explained within `<= 2` lines, or the miss reflects something else unrelated to later text such as rule sensitivity, quote/line anchoring, or stochastic variance).

## Output Format
Return **ONLY** a single valid JSON object (no markdown fences, no prose outside JSON) mapping each item `id` (e.g. `"H01"`) to:
```json
{
  "cause": "hindsight_explained_later" | "not_hindsight_other",
  "later_explanation_lines": [123],
  "note": "concise 1-sentence factual justification citing exact line numbers"
}
```
Set `later_explanation_lines` to `[]` when `cause == "not_hindsight_other"`.
