# Does reader-specific structure improve a single request?

[Approved scope](https://github.com/kmmbvnr/brainlint/issues/422).
Use the eight [whole source pages](sources.md). At least 1,000
whitespace-delimited words and 100 nonblank lines. No truncated input.
Each profile contains only a role and a goal. No author context.
Two independent readers marked needs and clean segments before running
any comparison. Freeze the intersection by first physical line. Require
both readers to independently map the masked reason to the same need,
allowing an alternative location for the same difficulty. One primary
need per suggestion. Count each recovered need once per run. Report
strict same-line matches as a sensitivity. Record alarms inside each
reader's clean range and the overlapping clean lines separately.

A asks an ordinary reader question. B adds term and premise rules and
constraints. Both use the same output format and eight-finding limit,
full source with physical line numbers on nonempty lines, Claude Code
2.1.346 with Sonnet 5.5 at low effort, three fresh runs per document
in shuffled order, no tools. C filters the exact output of B. Keep
only a unique literal substring on the reported line and compute its
half-open Unicode offsets. Reject missing or ambiguous anchors without
repair. Also filter A offline as a diagnostic control. No extra model
calls for validation. No judgement of meaning from matching strings.

Two independent masked judges, Luna and Astra, score all findings with
the full guide and profile. They see neither arm, key nor the other
votes. Ignore minor transcription defects when the intended passage
is clear. Share votes only for identical items in the same document.
Three attempts maximum on malformed judge ballots. Unfinished readings
remain incomplete and block a pass. A jointly useful finding requires
both judges to accept need, reason and next action and deny harm.
Report missed needs by document third and relation. Include useful
out-of-scope findings. Report individual and disputed votes separately.

Primary B minus A in mean document useful recall. Average the three
runs per document, then average documents equally. Pair bootstrap
10,000 draws within language with seed 422, percentile 95% interval.
Require at least +10 percentage points, lower bound above zero,
no decrease in pooled useful findings per message and no jointly
confirmed harmful actions. Report precision of diagnoses separately.
Use the same gates for C minus A. Check harms, time, cost, completion
and language splits. No release inference. Passing both comparisons
with no gain from filtering would support the prompt alone. Only
proceed to a cold-start trial if C passes and the validator adds
value. If C alone passes, compare filtered A before crediting the
structured request. An inconclusive result stops product development.

Combined limit $35. Reserve up to $11 for readings, $20 for judging,
$0.01 for quota checks. The balance and unused reserves are available
for the conditional interface trial. No automatic spending on errors.
