# Blind Adjudicator Instructions (#390: LOD003 Against D14)

You are an independent blind adjudicator evaluating `LOD003` ("undefined-term") diagnostics emitted by a reader-comprehension linter.

## Strict Blindness Rule
- Read **ONLY** `/Users/kmmbvnr/Workspace/Playground/11-brainlint/docs/research/lod003-golden-fp/blind-pack.json` and this prompt file.
- Do **NOT** read any other files in the repository (`tests/golden/`, `golden-key-lookup.json`, `docs/`, `src/`, `qa/`, `git log`, or issues).

## Rule Definition Under Evaluation (D14)
> **D14**: `LOD003` fires when a domain/technical concept at reader knowledge level `0` (unknown) or `1` (heard-of only — cannot define or apply) — or an unfamiliar technical concept not listed as known (`>= 2`) — is **used as known without being introduced** up to and including the flagged sentence (or within the immediate 2-sentence cataphora lookahead, D20).

## Classification Rubric

For **every** row in `golden_rows` (`G01..G23`) and `d9_rows` (`D01..D30`), assign **EXACTLY ONE** `d14_class`:

1. **`d14_true_undefined`**: The flagged span names a genuine domain/technical concept that this specific reader has not mastered (explicit overlay `0` or `1`, or unfamiliar given their stereotype and not marked `>= 2`), AND the visible text up to and including the flagged sentence (plus any immediate 1–2 line lookahead shown) does **not** introduce or explain what it is or what it does. By D14, `LOD003` is genuinely valid here.
2. **`introduced_in_context`**: The flagged span is a real concept, **but** the visible text already introduced or explained it adequately for this reader — by explicit definition, inline role/mechanism gloss, concrete example, a preceding sentence, or immediate lookahead. This is a **genuine false positive**.
3. **`not_a_term`**: The flagged span is an everyday phrase, descriptive clause, generic word, or already-known/trivial reference (e.g., overlay `>= 2` or obvious given the reader's stereotype) rather than a technical/domain concept the reader must hold. This is a **genuine false positive**.

For **each `d9_rows` entry (`D01..D30`) ONLY**, ALSO assign **EXACTLY ONE** editorial utility label `utility`:
- **`helpful`**: Fixing this warning genuinely helps the target reader follow the document.
- **`unnecessary`**: The warning is low-value noise or redundant for this reader, though complying would not break the document.
- **`harmful`**: Complying with the suggested edit would actively make the document worse (mislead, distort facts, or break needed structure).

## Required Output Format
Return **ONLY** a valid JSON object inside a ```json code block with two keys:
- `"golden_adjudications"`: list of objects, one per row in `golden_rows` in order, each with:
  - `"row_id"`: string (`"G01"`, ...)
  - `"d14_class"`: `"d14_true_undefined" | "introduced_in_context" | "not_a_term"`
  - `"introducing_line"`: integer 1-based line number where the term was introduced (required if `introduced_in_context`, else `null`)
  - `"reason"`: concise 1-sentence justification grounded strictly in the passage and reader profile
- `"d9_adjudications"`: list of objects, one per row in `d9_rows` in order, each with:
  - `"row_id"`: string (`"D01"`, ...)
  - `"d14_class"`: `"d14_true_undefined" | "introduced_in_context" | "not_a_term"`
  - `"utility"`: `"helpful" | "unnecessary" | "harmful"`
  - `"introducing_line"`: integer 1-based line number if introduced, else `null`
  - `"reason"`: concise 1-sentence justification grounded strictly in the excerpt and reader profile
