# Blind Adjudicator Instructions — #397 Step 0 (`LOD003` Earlier-Introduction Audit)

You are an independent blind editorial adjudicator. Read ONLY this prompt and `step0-blind-pack.json` in the same directory. Do NOT read any other files in the repository.

For each row in `golden` (`G01`–`G23`) and `d9` (`D01`–`D30`) of `step0-blind-pack.json`, inspect:
- `persona`: the reader's stereotype, goal, and explicit knowledge overlay (`0` = unknown, `1` = heard of only, `2` = operational/known, `3` = automated/known),
- `quote`: the exact term/phrase flagged by `LOD003` ("unfamiliar technical term, symbol, or domain concept used as known without being defined or explained"),
- `earlier_sentences`: all sentences strictly BEFORE the flagged sentence (`s1 .. s_{k-1}`),
- `flag_sentence`: the flagged sentence (`s_k`),
- `next_sentences`: the next 1–2 sentences (`s_{k+1}, s_{k+2}`).

Classify each row strictly from the text into the following JSON fields:

1. `is_genuine_fp` (`bool`):
   - `true` if flagging `LOD003` on `quote` at `flag_sentence` is a false positive for this reader (because the term is already introduced/explained in context, already known to this reader, or is an ordinary everyday phrase / UI label rather than an unexplained domain term).
   - `false` if `quote` is genuinely an unexplained unfamiliar domain term or heard-of-only concept (`level 0–1`) used without explanation for this reader.
2. `intro_timing` (one of 5 strings):
   - `"earlier_sentence"`: the term (or its direct root/referent) was introduced or mentioned in a sentence **strictly before** `flag_sentence` (inside `earlier_sentences`, whether on an earlier line or an earlier sentence on the same line!).
   - `"same_sentence"`: NOT introduced in `earlier_sentences`, but defined, glossed, or role-explained inline inside `flag_sentence` itself (or its table row).
   - `"next_sentence"`: NOT introduced in `earlier_sentences` or `flag_sentence`, but explained immediately in `next_sentences`.
   - `"never_introduced"`: an unfamiliar domain term that is never introduced or explained in the visible text.
   - `"not_a_term"`: an everyday word, transparent descriptive phrase, clause, or obvious UI label (not a domain term needing introduction). Note: if a compound phrase like `"half-written data page"` uses a domain concept (`"data page"`) introduced in an earlier sentence, choose `"earlier_sentence"` only if the flagged barrier is that domain concept, or `"not_a_term"` if the flagged phrase itself is just a transparent plain-language modifier/phrase. Be consistent and explain in `reason`.
3. `earlier_intro_sid` (`string | null`):
   - If `intro_timing == "earlier_sentence"`, the exact sentence `id` (e.g. `"s3"`, `"s42"`) from `earlier_sentences` where the term was most substantively introduced (preferring `defined` / `role_described` / `worked_example` over an earlier bare `named_only` mention).
   - Otherwise `null`.
4. `earlier_intro_how` (`"named_only" | "defined" | "role_described" | "worked_example" | null`):
   - Required when `intro_timing == "earlier_sentence"`, else `null`:
     - `"named_only"`: mentioned bare in `earlier_sentences` without explaining what it is or what it does.
     - `"defined"`: explicitly defined or glossed in `earlier_sentences`.
     - `"role_described"`: `earlier_sentences` concretely explains what it does, its role, or how it fits into the mechanism.
     - `"worked_example"`: `earlier_sentences` demonstrates it with a concrete worked example or walkthrough.
5. `reason` (`string`): one concise sentence citing exact sentence ID(s) and line number(s).

Return ONLY a valid JSON object of the form:
```json
{
  "golden": {
    "G01": {
      "is_genuine_fp": false,
      "intro_timing": "never_introduced",
      "earlier_intro_sid": null,
      "earlier_intro_how": null,
      "reason": "..."
    }
  },
  "d9": {
    "D01": { ... }
  }
}
```
Include ALL 23 `golden` rows (`G01`–`G23`) and ALL 30 `d9` rows (`D01`–`D30`).
