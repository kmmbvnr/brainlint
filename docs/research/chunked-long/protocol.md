# Does section-by-section chunked CLI orchestration improve review on long guides?

[Approved scope](https://github.com/kmmbvnr/brainlint/issues/473) · [Concept tracker](https://github.com/kmmbvnr/brainlint/issues/422)

Use the eight fresh [long technical guides](sources.md), disjoint from #464, #470, and #472.
Every guide is a complete source page with at least 500 physical lines and at least 2,500
whitespace-delimited words, fitting intact in the model's context window without truncation.
Each reader profile supplies only a realistic role and goal (no supplied misconceptions,
prior-knowledge lists, or author chat).

Two independent blind first readers (`first153`, `first924`) read each complete guide in
different document orders and mark genuine comprehension barriers and one contiguous clean
passage (at least five nonblank lines) before any live arm runs. Freeze the intersection
by first physical line. After live runs, the same two readers independently map masked
proposals (physical line and reason only) to the shared needs, allowing an alternative
location when describing the same underlying difficulty. Require both readers to agree on
the mapping. Count each recovered need at most once per run, and report strict exact
first-line matches separately.

Compare three arms on the same host model (`claude-sonnet-5-5` at `--effort low` via Claude
Code CLI, three independent runs per document in shuffled order, 72 total readings):

- **A (Ordinary whole-doc baseline):** One plain reader question on the entire guide
  (matching #472 Arm A, up to 12 findings, no tools).
- **B (Structured whole-doc baseline):** One structured term-and-premise request on the
  entire guide (matching #472 Arm B, up to 12 findings, no tools).
- **C (Section-chunked CLI orchestrator):** A local offline CLI (`chunk473.py`, no API key,
  no network) exposed to one clean Claude Code session via a stdio MCP bridge (`bridge473.py`,
  no file tools, no project settings). The CLI deterministically splits the guide at natural
  heading boundaries outside fenced code blocks into chunks targeting ~90–170 lines,
  revealing one chunk at a time. Prior chunks stay verbatim in the session's conversation
  history (lossless prior context with prompt caching), while future chunks remain hidden.
  Each step asks only about the current chunk `[lo, hi]`, explicitly normalizes `[]` on
  clean chunks, caps findings at 4 per chunk, validates line numbers and unique exact quotes
  deterministically (requesting correction on invalid replies), and saves all validated
  chunk findings without a destructive full-text post-checker.

All three arms return the exact same four-field finding schema (`line`, `quote`, `reason`,
`action`). Two independent masked judges (`gpt-6-luna` seed 713, `gpt-6-astra` seed 428,
`store=false`, `reasoning.effort=low`) evaluate every unique proposal per document in
shuffled batches of up to 8 items with the full guide and profile, blind to arm, key, and
each other's votes. A jointly useful finding requires both judges to vote `yes` on `need`,
`correct`, and `useful`, and `no` on `harm`. Joint harm requires both judges to vote `yes`
on `harm`. Incomplete runs remain in the denominator with zero delivered benefit.

Primary endpoint: equal-weight mean document useful recall for `C - A` and `C - B`
(averaging the 3 runs per document, then averaging all 8 documents equally), with 10,000
paired within-language bootstrap draws (seed 473) for percentile 95% confidence intervals.

Pass gates:
1. Arm C beats **both** A and B by at least +10 percentage points with 95% CI lower bound > 0.
2. Pooled useful share (`useful%`) of Arm C is at least 50% and not more than 5 percentage
   points below Arm B.
3. Zero jointly confirmed harmful actions (`harm == 0`).
4. Complete execution on all 24/24 Arm C readings.

Budget cap: $30.00 total from the remaining $58.93 in the #422 $100 study pool (up to $15
for Claude readings, $12 for OpenAI marking/linking/judging, and $3 for probes/smoke).
No changes to shipped CLI or defaults.
