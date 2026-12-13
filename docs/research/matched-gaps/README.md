# #438 Controlled reading gaps

The experiment tests which missing premises (LOD002) and undefined terms
(LOD003) block a specific reader. These AI judgments have no human calibration.
[Protocol](protocol.md) · [Issue](https://github.com/kmmbvnr/brainlint/issues/438)
· [Design decision](https://github.com/kmmbvnr/brainlint/issues/422)

## Decision for #422

**Keep the current defaults during research.** On these synthetic topics
the direct flagship is the strongest candidate for *finding definitions*
to send for a second check. Its LOD003 warnings stayed silent on all
336 definition controls. Its LOD002 advice on those same controls
needs separate evaluation. For *missing premises*, test a request for
evidence before proposing a concrete repair. All results are AI-reviewed.

| Task | CLI useful hits | Direct Luna | Direct Astra | Verdict for a default switch |
|---|---:|---:|---:|---|
| LOD002 missing premise | 8–10/24 | 9–12/24 | 18–23/24 | Both fail. LOD002 harms include 3 Astra and 61 Luna findings. |
| LOD003 undefined term | 6–8/24 | 11–15/24 | 24/24 | Luna fails on harm. Astra LOD003 merits a separate test. Overall evidence is insufficient. |

The denominator is eight primary topics times three runs. Ranges show
the effect of unresolved edits. [Tables](tables.md) report each contrast,
language, run, paired interval, stability, cost and first useful rank.
The primary measure credits a useful diagnosis at the right line even if
the rule label is wrong. The stricter complete-group test requires the
correct label on definite positives. No arm passed all 24 readings of any
one topic in any run. Each arm had 24 failed topic-runs per rule.

### Exploratory split by emitted rule

The primary table groups readings by **intended task** and credits any useful
repair at the target. The [per-label tables](tables.md) are an exploratory
analysis requested after unblinding. They separate what readers saw from
what each rule emitted. Filtering by label after a run cannot simulate
turning other rules off or establish a promotion decision.

### What changed the decision

- **Missing premise.** CLI and Astra both located the correct rule and line
  23/24 times. Astra's worst-case useful gain is 33.3 percentage points
  (paired 95% interval 16.7 to 54.2), with five topic wins and three ties.
  The two-sided sign test gives p = 0.0625. Two English topics have key
  defects described below. On the control about course admission, Astra
  turned an incidental email requirement into a new condition on who
  wins the place (1-gpt-6-astra-07-early-0-0). The CLI sometimes supplied
  a reason absent from the text, such as a flooded path being impassable
  when only a local routing rule was known to the author (1-cli-03-missing-1-0).
  Both primary systems found 23/24 exact locations. The useful-recall
  difference concerns the edits. Two of Astra's three harms added an
  email condition on topic 07. The third dismissed the stamp as a sorting
  cue on topic 08. Across these topics the 134 jointly harmful CLI findings
  include 59 LOD002, four LOD003 and **71 RED001**. The 91 RED001 deletion
  suggestions (severity `info`) include 20 unresolved and zero agreed useful
  edits. Direct arms had no dedicated redundancy rule. This makes aggregate
  harm counts unsuitable for comparing bridge rules. Only 3/336 CLI
  controls and 35/336 Astra controls received an LOD002 warning, compared
  with 61 and 40 respectively under any label. See #439 for deletion tests.
- **Undefined term.** Even the conservative paired estimate favors Astra
  by 66.7 points (50.0 to 79.2, seven wins, one tie, p = 0.015625).
  CLI labeled 4/24 correctly. Another 9/24 had a warning on the right
  line under a different rule, including four useful repairs. One CLI
  edit described a pattern fold as a curved mark without support
  (2-cli-10-missing-0-0). CLI, direct Luna and Astra had 32, 60 and zero
  jointly harmful findings across all variants. Six Astra findings still
  have a minority harm flag across labels. Of 118 Astra LOD003 findings,
  117 were useful, one unresolved and zero jointly harmful. Astra located
  23/24 primary targets under the exact label. LOD003 alone alerted on
  0/336 controls for Astra and 1/336 for CLI. Across labels Astra alerted
  on 70/336 controls against 15/336 for CLI. All 72 individual Astra
  findings on those 70 readings were LOD002. Of these, 64 remain unresolved,
  five were judged useful and three unnecessary. The key protects only
  the focal need. Topic 15 leaves the player's colour unspecified and
  topic 12 leaves cross-year household matching unexplained.
  Calling all 70 readings false alarms would overstate the evidence.
- **Timing.** With an incidental prior and a later repair, CLI withdrew
  the expected rule near that repair in 46/48 bridge and 14/48 definition
  readings. Zero visible exact warnings survived in either stratum and
  zero useful moves were credited. A recorded lookahead includes every
  candidate next sentence in the window. It cannot identify the exact
  repairing sentence. Astra had no useful bridge moves confirmed and
  four useful definition moves. Whole-document arms cannot supply blind
  incremental traces. The 'late' criterion deliberately asks for action
  even when the shipped two-sentence policy allows withdrawal.
- **Limits.** Two judges agreed on all five axes for 1,028/1,537 distinct
  proposals. Their agreement on harm alone was 1,424/1,537. They had
  already read related examples and knew some conventions from other
  variants. Neither judge saw the key or arm labels. The direct prompt
  explicitly names two rules plus OTHER, while the CLI chooses among
  its shipped rules. The direct prompt says “Do not invent facts”.
  [Shipped Stage 2](../../../src/brainlint/reader_decider.py#L145)
  requires an LOD003 edit to directly explain the quoted term. The reader
  cannot infer fictional conventions from an unsupported use alone, so
  this instruction pressures the CLI to supply a definition without evidence.
  Test allowing an author clarification request while holding the model and
  context fixed. Architecture, label space, edit instructions and model vary together.
  These results cannot isolate the benefit of state or justify a general
  claim about real readers. Use #440 to separate those effects.

### Run accounting

The 3,456 jobs produced 1,540 findings in 11,728 API requests. Three
scheduled smoke jobs ran first, followed by batches of up to 24 workers.
The cost ledger and independent usage replay both give $10.910505 rounded
up under a $20 cap. Times are per reading under concurrent load. All 1,152
CLI recordings replayed to the same trace and final diagnostics. The panel
is retired. The production tree and default settings are unchanged.

## Independent first readings

Before any model comparison, two assistants in separate sessions without
chat history read 320 distinct inputs each. They received a goal, role,
one prior fact and only the passage through the point under test. Each
recorded the first blocking sentence, clear reading, or uncertainty.
Identical missing and delayed prefixes were shown once per judge.
Cases with different knowledge or experience are repeated observations
on the same topic. They do not provide 320 independent topics.

| Reading set | Prefixes | Gaps in key | A matches key | B matches key | Judges agree | Both match key |
|---|---:|---:|---:|---:|---:|---:|
| Initial missing links, incidental prior | 32 | 32 | 30 | 30 | 32 | 30 |
| All | 320 | 96 | 310 | 308 | 318 | 308 |
| LOD002 | 160 | 48 | 150 | 148 | 158 | 148 |
| LOD003 | 160 | 48 | 160 | 160 | 160 | 160 |
| English | 160 | 48 | 150 | 148 | 158 | 148 |
| Russian | 160 | 48 | 160 | 160 | 160 | 160 |

First exposure contained only positives, so specificity cannot be inferred
from the first row. Later batches can benefit from familiarity. Readers
in the same model family can share errors. Agreement here concerns the
first sentence only. It cannot validate causes, action quality or clinical,
educational or commercial benefit.

All mismatches come from two English LOD002 topics. In the route note,
moving the explanation earlier leaves “that water level” without an
antecedent. Both judges flagged the nominal clear control for the incidental
prior. B also flagged it for the knowledgeable readers. In the booking guide,
both judges needed a definition of “pencil mode” at line 2, before the keyed
causal step. This also affected the question intended to defer explanation.
These are defects in the controls. Preserve the original judgments. Report
sensitivity without the two clusters separately. That leaves only two EN
topics for LOD002, below the required four. Treat apparent advantages on
that rule as inconclusive for adoption.

## Structural controls

The 12 [#434](../panel-audit/README.md) screens cover each rule, EN, RU
and both languages for prefixes and full texts. The largest combined
balanced accuracy is 63.1%. No control crosses 80%. Fixed counts are
expected from matching. No arm sees case IDs, within-group order, keys
or panel frequencies. Local labels and the phrasing of hypotheses still
make these synthetic tasks easier than some naturally occurring prose.

## Offline reconstruction

From this directory with the project environment active, export
`PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1`. Run
`python run.py` to check locks and enumerate the job matrix,
`python panel.py` for the 300-shuffle screens, `python prefix.py`
for ballot counts and `python -m pytest -q test_study.py` for the offline
checks. Model execution is opt-in and requires a separate issue budget.

For a completed run, `python replay_matched.py` checks 3,456 expected records,
replays the 1,152 CLI traces and final diagnostics offline, and recomputes
the upper cost from usage. Inspect the ledger separately on interrupted
runs because unmatched reservations can include requests without usage.
Run `python actions.py` once to create two independent masked files.
Identical reader, text, location, diagnosis and edit receive the same vote
within each session. Each emission still counts in the original order.

After collecting both ballots, `python score_matched.py` checks coverage
and reports rates, raw counts, complete groups, stability and paired
intervals. With neither ballot it reports technical metrics only. Missing
or invalid responses suppress the point estimate of useful recall. The
lower bound counts confirmed hits and the upper bound adds at most one hit
per missing positive or positive with an unresolved edit at the required
location. A dissenting harm vote stays visible even without consensus.

### Recreate the released artifacts

On a fresh checkout in this directory, with the offline environment above,
run these commands once. The archive contains only the expected named JSON
records. It excludes the live database, client configuration and caches.

```sh
shasum -a 256 -c first.sha256 run.sha256 scoring.sha256
python archive.py
python replay_matched.py
python batches.py ./raw/masked
(cd raw/masked && shasum -a 256 -c ../../batches.sha256)
python score_matched.py > raw/report.json
python audit_votes.py
python tables.py > raw/tables.md
diff -u tables.md raw/tables.md
```

The review used the same masks as actions.py, issued in blocks as the run
progressed. Each block covers 240 consecutive jobs of the shuffled schedule
except the short last block. The first scheduled job of each arm served as
the live smoke check and retained its original position in the schedule.
Within each block, opaque hashes determine a different order for each judge.
Repeated identical proposals only appear in the first block where they occur.
The collector checks both complete ballots against the unbatched mask.
Neither system identities nor verdicts from the other judge were shown.

The inference locks precede model execution. Batching, archive utilities
and presentation tables were added during collection. They do not change
the frozen inputs or primary scoring. The reported cost is a conservative
estimate using historical rates for all inputs, including cache hits,
with the additional billed cache-write allowance. It is not an invoice.
