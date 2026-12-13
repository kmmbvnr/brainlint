# Priority pilot · #422

New convenience sample of complete documentation pages. Role and goal only.
Two independent fresh Codex readers apply first.md before any review call.
No human labels. Freeze checksums before collection. Claude Code with tools
disabled, low effort, one fresh Sonnet session per call. Three repeats.
Randomize within discovery (A ordinary, B extra criteria, P pool) and
ranking (C extra criteria, D ordinary). Each repeat has its own shuffled
pool of up to eight. IDs are positional in that shuffle. Only C/D see it.
A/B and C/D differ within each pair only by RULES. No product code.

Mask by document and unique exact line/reason/action tuple, shuffled
separately per evaluator, no arm or position. Each reader maps each item
to one of their own original marks (one-based array index) or 0 if no
clear match. Match the same concrete difficulty in context, not broad
themes. Ignore instruction quality for matching. No retrospective marks.
Separately Haiku and Luna judge usefulness and harm blind to both keys.
Primary credit requires a match and both useful votes without harm.
Also show matches alone. Harm requires two harm votes, counted per
displayed instruction. Report disagreements. No paid retries for review.
Malformed arrays score zero, invalid slots and repeats of a need get zero,
truncate at the cap. Retain all trials. Up to three tries per malformed
judge packet. Missing ballots or failed review calls prevent a positive
decision. Shared $15 cap for metered calls. Host agent work is unmetered
here. No live call in tests.

For each reader independently, divide discounted top-three gain by
the ideal three original marks (zero if key empty). Count missed
severity-3 marks under the same useful criterion. Random baseline is
the exact expectation from sampling pool positions without replacement.
Oracle selects the best available distinct useful hits per key. Average
both readers and three repeats within document. Average documents equally.
Paired bootstrap within EN and RU (40,000 draws, seed 42233), Bonferroni
97.5% percentile intervals for B minus A and C minus D. Require positive
lower bound and no increase in critical misses or confirmed harm per
contrast. No claim about human outcomes, full recall or release readiness.
