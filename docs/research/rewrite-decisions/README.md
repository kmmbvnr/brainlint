# Choosing the first implementation of each Brainlint warning

[Concept issue](https://github.com/kmmbvnr/brainlint/issues/422) ·
[Validation tracker](https://github.com/kmmbvnr/brainlint/issues/442) ·
[Decision criteria](../../METHODOLOGY.md#numeric-promotion-bar-and-sealed-panel-lifecycle-361)

## Proposal for owner review

The owner chooses the form of v1 after
[#470](https://github.com/kmmbvnr/brainlint/issues/470). Keep both open.

- **A CLI that guides the agent.** The tool prints one request at a
  time, including instructions, visible text and answer format. The
  host's model does the reading in fresh contexts. The tool verifies
  and stores each answer before revealing more text. It returns a
  bounded instruction per finding. No skill file, API key or network
  access in the tool. This is the next experiment.
- **A programmatic core.** Code manages state, dispatches selected
  models directly and records decisions. Keep the shipped CLI as a
  baseline. Its results cannot establish how a rebuilt core would perform.

Prefer the guided CLI if an agent starting with just the command
completes the protocol in isolation, adds confirmed value over one
plain request on the same model, preserves coverage against the shipped
CLI across rules and languages and keeps informed alerts and cost per
benefit within the frozen limits. Check whether the cheaper host retains
those gains. If isolation or repeatability fails, prioritize testing
scripted orchestration. If the plain request ties the guided CLI,
simplify before choosing either. Inconclusive results leave the choice
open. Apply #437 separately before any promotion.

### What the writing agent receives

Brainlint returns a
reader-specific diagnosis with source evidence. **An external writing
model owns every edit**, including wording, questions for the author,
moves and deletions. There is no rewrite engine or proposed text field
in the detector. A rejected edit cannot erase a valid finding.

Each finding carries a bounded next step and constraints alongside
the evidence. For example, a stripe marks crates eligible for release
on weekdays, but the passage never identifies the eligible group.
Ask the author which crates qualify. Do not infer that all crates
qualify. Preserve the weekday condition. This directs the agent without
supplying replacement prose. Judge that instruction separately for
actionability, unnecessary questions, invented facts and loss of
constraints. Compare the same writer given evidence alone and given
evidence plus the instruction. Keep instruction harm distinct from
diagnosis accuracy and final edit harm.

Index the document once. Share evidence across detectors while checking
each reading relation separately. One model request can serve several
detectors. Use code for offsets, quote checks, state and replay.

The first vertical slice should find undefined terms. Use a strong
whole-document model for candidate coverage, then verify first use
from the reader's prefix. Do not put a hard candidate screen ahead of it.
Keep the first comprehension failure separate from later author advice.
This is a prototype selection. No proposed replacement meets all
[#437](https://github.com/kmmbvnr/brainlint/issues/437) promotion gates.
Existing software and defaults remain unchanged.

| Rule | First implementation | Place in the rewrite |
|---|---|---|
| LOD003 | Full-document proposals, prefix verification | First prototype |
| LOD002 | Whole-text candidates, prefix check against prior facts | Second prototype |
| REF001 | Joint review, explicit anchor check | Third prototype |
| MIS001 | Incremental review with a belief record and separate verification | Alongside REF001, only with a supplied belief |
| QUD002 | Extract questions and bind sources by reader and section | Experimental |
| QUD001 | Check purpose against visible structure | Opt-in experiment |
| QUD003 | Group unresolved dependencies from QUD002 | No separate warning |
| RED001 | Identify repeated contributions and surviving support | Information only in experiments |
| RED002 | Check relevance against an explicit goal | Defer |
| LOD001 | Recover interacting operations | Defer |
| MEM001 | Check competing entities and distinguishing cues | Defer |

## Why change the original plan?

On [eight long documents](../skill-study/README.md)
the CLI delivered 70 jointly accepted diagnoses in 200 messages.
**66 of those 70 were terms.** A whole-text gpt-6-luna reader at low
effort, before checking, identified 16 missing steps and seven belief
conflicts versus zero and three for CLI under the proposed labels.
Across repeats the CLI and pooled skill readers (B, C0, D0) covered 45
and 39 confirmed reader-lines, sharing only eight. This exploratory
breakdown motivates complementary detectors. It cannot establish gains
from pooling strategies with different budgets.

Before checking, the sequential reader matched five keyed needs
versus eight for the whole reader. The checker was explicitly told to
remove resolved findings. It discarded 15 accepted diagnoses from
48 whole-reader proposals. Preserve the first observation before
checking later evidence. Even CLI missed 78 of 90 opportunities
(30 distinct needs read three times). No arm offers adequate coverage.

All arms also generated edits. The checked sequential arm produced
eight jointly useful lines against 42 for CLI. The original second
judge hit quota. On the original 205 proposals the planned pair gave
CLI and sequential 12 and ten useful edits versus 17 and five with
the replacement judge. The full comparison uses the replacement on
every case. It cannot isolate the effect of prompt, host or model.
A stronger host model remains untested. Both designs need offline replay.

1. **The cheap screen can discard the target.** I replayed shipped Stage 1
   and counted calls to Stage 2 at each premarked positive. In #455
   only 9/24 missing terms reached Stage 2. Even a perfect classifier
   restricted to those candidates could not meet the 50% recall floor.
   In #438, 22/24 reached Stage 2 but only 4/24 survived on the exact
   label. Both screening and later judgment can lose the need.
2. **Providing a fact is different from knowing its name.** In
   [#440](../reader-inputs/README.md), removing prefix context raised
   incremental alarms on explained terms from 0/24 to 20/24. Yet only
   one positive topic ever carried accumulated reader decisions.
   In [#455](../retained-state/README.md), under a deliberately shortened
   window, an unrelated stored name shifted two topics across
   other rules’ thresholds. General term suppression was not established. Retrieve
   the earlier teaching sentence and preserve what it actually establishes.
3. **A correct line can still produce bad advice.** In
   [#451](../repair-contract/README.md), requesting unsupported evidence
   gave 21/22 confirmed useful premise edits on detected targets. The
   exploratory lower gain over shipped advice was 25 points, five topic
   wins and three ties. There was no demonstrated advantage over direct
   Astra. All missing facts were local inventions. A verified definition
   may save a needless author question for a standard term.
4. **Independent observations constrain interpretation.**
   [#441](../plaba/README.md) found lower reported understanding where
   warnings recurred. Adding CLI warnings to text features reduced held-out
   squared error by 0.022 (−0.080 to 0.111). Even the other two readers'
   mean gave 0.057. This small licensed English subset cannot choose
   a system. Opposite exploratory slopes for terms and premises warrant
   keeping the two relations separate.

### Offline screen audit

| Archive | Premise access / proposed / delivered | Term access / proposed / delivered |
|---|---|---|
| [#438](../matched-gaps/README.md) | 24 / 24 / 23 | 22 / 5 / 4 |
| [#440](../reader-inputs/README.md) | 24 / 20 / 20 | 21 / 20 / 20 |
| [#451](../repair-contract/README.md) | 23 / 23 / 22 | 18 / 15 / 15 |
| [#455](../retained-state/README.md) | outside scope | 9 / 9 / 9 |

Each cell has 24 readings of eight topics. Access means any Stage 2
call at the exact target, regardless of which predicate triggered it.
Proposed counts the exact incremental rule. Delivered means final exact label and line. For #438 only the primary variant enters. Its task score can also
credit another label. No claims about alternative thresholds or about
a passage reviewer allowed to inspect unscreened sentences. Repeated
runs are dependent. These panels are retired. [Counts by language](screen.txt).

## What to build

Model names describe the tested baselines. The host supplies the model
when the CLI guides the agent. For structural and deferred methods without a supported
model comparison, no model selection follows. For each relation below, the verdict concerns the proposed new default.
**Fail** means the observed route violates a gate. **Insufficient**
means there is no qualifying test of the selected implementation.
A failed baseline does not establish that an alternative works.

### LOD003 — undefined term

Read the whole document to propose terms and first uses, retaining exact spans.
For each candidate collect any prior definition, table row, relevant
code and explicit reader mastery. Ask whether the meaning needed for
the current action follows from those sources. An occurrence by itself
does not teach a concept. Record the missing meaning and the
closest earlier evidence. Mark ambiguous scope as uncertain. A later
gloss gets its own span and cannot establish earlier mastery.

[#424](../d9-direct-vs-iterative/README.md) observed 76.5% versus 21.9%
reproducibility of ever-emitted sentence cells for direct Astra and
the shipped reader. This covers the whole arm. The strongest specific
signal is 23/24 exact term hits and 0/336 term alerts on controls in
#438. The same arm made 72 premise suggestions on 70 control readings.
In [#460](../term-routing/README.md), term-only Astra gave 24/24
useful exact standard definitions or repairs and 21/24 local repairs.
Across both sets Astra hit 45/48 exact targets and CLI hit 16/48.
Of those 16, only 12 edits were jointly useful. Location alone does
not establish that a detector diagnosed the right problem.
The shipped access mask preserved only 12 and 15. Lowering the term
threshold to 0.50 preserved 15 and 18. Neither mask meets the zero-loss
goal. Unscreened Astra still alerted somewhere on 10/48 standard and
1/48 local controls despite zero target alerts. It cost more per
useful hit than CLI. **Fail** for both masks and raw delivery.
Four of seven blocked topics scored 0.01–0.08. Even crediting
other labels gives CLI just 14 confirmed useful target repairs in 48
readings. Direct Luna with independent verification is the cost
challenger. It helped on 41 versus 45 at about 1/60 the model cost
but drew three confirmed harms and six needless author requests.
Compare both on first-use detection, informed silence and cost per
confirmed diagnosis. Prefer Luna if it matches coverage and safety
at lower cost. Evaluate external writing on the same findings separately.
**Insufficient.** Prototype first, without a shared five-rule default.

### LOD002 — missing premise

Run a whole-text reader for candidate conclusions, instructions
and implicit transitions. Independently check each against the prefix
in a fresh context. Compare with prefix-only discovery to measure
what the whole reader overlooks when explanations come later. Carry the claim, the nearest supporting
span and the explicit prior. When the connection is absent, record the unsupported
step and its dependencies. Preserve uncertainty if several premises
could connect them. Link any later support separately. In #440 the shipped and reset readers
both had 0/24 target alarms for informed readers versus 11/24 for
direct Astra. In #438 both found 23/24 missing premises. These are
different prompts. **Fail** for unguarded advice on agreed harm.
**Insufficient** for the proposed checked route.


### REF001 — unresolved reference

Choose joint candidate review with MIS001 when there is a stated
belief. For each reference retain the possible anchors in the prefix,
their roles and distinguishing facts. Include definite descriptions,
omitted subjects and pronouns. Cheap language cues can add candidates.
They cannot exclude a sentence. Require either no supported anchor or
an ambiguity that changes the action. Return competing anchors and the
distinction the reader lacks. Keep unfamiliarity and ambiguity as
separate findings linked to the same span.

In [#458](../focused-rules/README.md) joint Luna helped on 18–21/24
versus 10–16/24 for separate calls. Splitting raised informed alerts
from 3 to 10 of 24 and introduced harm. CLI delivered 20 targets but
only 8–11 useful repairs. **Fail** for split and unguarded routes.
**Insufficient** for joint proposals checked against prefix anchors.
Switch only if separate review improves diagnostic recall without losing
control silence or increasing resources per confirmed diagnosis.

### MIS001 — stated misconception

Use the prefix to check the belief at the first prediction.
Include whole-text conflict candidates from the same pass as LOD002
and test the added coverage against the incremental baseline.
Share candidate extraction with REF001 where possible. Keep a separate
record for each explicit belief, the contradictory fact, any denial,
and the mechanism needed at the next dependent prediction. Restrict
the check to that belief and scope. Without a stated belief, skip it.
Neither automatic erasure after denial nor indefinite persistence
wins in [#274](../belief-persistence/README.md), both score 14/20.
Flag the unsupported prediction and cite the missing causal link.
Avoid inferring a general policy from one allowed action.

In #458 CLI admitted 18/24 targets, proposed 18 and delivered four.
Two delivered edits were harmful. The blocker check accounted for
13 of 14 losses. Seven would clear the other checks at the reference
floor of 0.30. This exposed comparison cannot select a threshold.
The fresh [#463](../belief-gate/README.md) test settles the immediate
choice. Keep 0.50 in the baseline. Both judges accepted location and
diagnosis on all 15 delivered gap warnings. Ten edits were harmful.
At 0.30 four extra warnings yielded one useful repair and three harms.
The blocker score cannot separate safe edits here. Only six control
candidates were in the changed band, all failed another check.
No inference of control safety follows. Keep the conflict evidence available
even when the external writer fails. Reconsider the detector if upstream misses persist on different tasks. Joint Astra already
introduced six harms and separate Astra eleven. **Fail** for those
repairs. **Insufficient** for the guarded route. A release threshold
is outside this design decision.

### RED001 — expendable repetition

Read the full section to locate repeated contributions within it.
Trace each condition, exception, motivating question and instruction
to another supporting span in the document. Prefer marking the later
occurrence when both play the same role. Abstain if an answer would
lose support or equivalence is uncertain. Return the two locations
and their shared role. Only the external model can propose a cut.

In [#439](../balanced-cuts/README.md) CLI missed all 15 safe second
copies. Both direct arms found all 15 and preserved 18 protected ones.
Across the panel Astra had eight confirmed harms and Luna 14. Astra's
harms cluster on two imperfect topics. Its smaller count and 27/33
paired contrasts versus 26/33 make it a reference for testing, with
no established superiority. CLI also had 71 harmful cuts on #438
bridge texts. **Fail** for raw cuts. **Insufficient** for comparative
verification. Evaluate shortening separately at matched achieved
lengths. A safe isolated cut cannot qualify a rewritten document.

### QUD001 — unclear purpose

Prototype an opt-in section check using the reader goal, visible title,
heading, opening and first explanatory block. Ask which question the
reader can infer before engaging with the mechanism. Cite the missing
connection and locate any later purpose statement. Abstain
when several goals are plausible. [Bounded preview](../clause-preview/README.md)
improved first actions from 10/18 to 16/18 with supplied dependencies,
versus 12/18 for ordinary CLI. **Insufficient** for automatic purpose
inference. Require gains with automatically extracted structure and
silence on intentionally delayed explanations.

### QUD002 — unanswered question

Extract explicit questions and task headings deterministically, excluding
citations and rhetorical devices. Associate each with readers who need
the answer. Search its section including code, commands and tables.
Have a semantic verifier cite an executable answer or identify the exact
missing step. Reject answers that conflict with the instructions.
Distinguish a pending question while reading from a missing answer at
section end. Keep experimental.

[Automatic binding](../automatic-structural-answer/README.md) gave
16/16 first actions on two fresh command families but accepted five
nonanswers on older controls. [Question ownership](../question-ownership/README.md)
shows the cost of a shared closure across personas. **Insufficient**
for the proposed verifier. Require structurally different tasks,
per-reader controls and regressions for those false closures before
considering promotion.

### QUD003 — too many open questions

Derive a grouped view from QUD002 at each section boundary. Keep only
verified unresolved prerequisites for the same reader. Show their
shared dependency once. No extra model call or standalone alert.
The [theory audit](../theory-audit.md) gives no validated count at
which a reader is overloaded. **Insufficient.** Reconsider only if
grouping improves the first author action over individual reminders
at equal counts and different dependency structures.

### RED002 — digression

Defer. Have a section reviewer trace the paragraph to the reader's
explicit goal. Cite where it becomes relevant. Protect examples,
qualifications and evidence. Abstain on uncertain purpose.
[Two published revisions](../publication-transfer/README.md) yielded
six candidates with no overlap with either changed aside. **Insufficient.**
Require agreement on useful moves in other genres and no loss of
necessary context before an opt-in trial.

### LOD001 — integration load

Defer. First extract the operands, branches and earlier results that
must be combined at one step. Cite the dependent operations
and any missing intermediate result. Ignore
independent lists. Abstain when the dependency cannot be reconstructed.
[Integration load](../integration-load/README.md) found 16/24 expected
lines but zero useful first suggestions. Counting names tied a copying
task with a nested calculation. **Insufficient** for a dependency
observer. Require correct relations and useful restructuring on
matched vocabulary with different operations.

### MEM001 — reminder needed

Defer. Use distance to retrieve potential competitors, then check
whether the current task requires distinguishing similar entities and
whether the text already repeats the distinguishing feature. Report the
competing entities and the absent distinguishing cue.
[Memory reminders](../memory-reminders/README.md) found 0/24 alerts
and a punctuation-sensitive long control. #455 describes model state,
without measuring human forgetting. **Insufficient.** Require stable
decisions under punctuation changes and benefit against equally distant
controls without a competitor. Claims about actual forgetting need
reader validation.

## Build and evaluate in order

1. Index sentences, clauses, headings, tables and code with stable source
   offsets. Store each reader's goal, explicit knowledge and stated
   misconceptions separately. Derived facts must point back to the
   passage and the point at which they became available. Missing evidence
   stays unknown. Never silently add an inferred prior to a profile.
2. Start with terms, then premises, then anchors and supplied beliefs.
   Record the reader, need, source span, candidate, evidence available at
   that point, any later resolution and reason for rejection. Keep the
   first blocked action independent of the final edit. A whole-document
   proposal needs a fresh prefix check without the proposed explanation
   or later text. Measure lost candidates at every boundary.
3. Give each finding an ID, rule, reader goal, first affected span,
   supporting spans, missing information, uncertainty, next step and limits. Save the
   visible prefix boundary at sentence level. A fresh reader sees
   only the profile and prefix. Link later resolutions by ID. Group
   duplicate findings without losing per-reader evidence. Rank by
   earliest blocked action. The external model can request missing
   facts or draft changes. Assess those changes on the full document.
4. Keep [#453](../pause-notice/README.md) as research only. The archived
   patch uses base `a3251df`. No CLI setting ships. The trial found two
   exact useful hits in 144 primary gap readings. Of eight displayed
   notices, six were helpful including alternate diagnoses and two
   harmful. The 48 primary premise withdrawals included 46 failing
   the blocker check. All gate questions already see the explanation. On matched
   #438 premises, 45/45 candidates passed the blocker test without the
   later explanation versus 3/46 with it. Record the first interruption
   before showing more text. Later checks may add a resolution location
   without changing the first observation. Follow-up
   [#467](https://github.com/kmmbvnr/brainlint/issues/467) awaits a product decision. This comparison
   cannot decide whether notices would help authors.
5. Test section obligations before deriving groups. Evaluate the purpose
   check separately. Test external editing separately for preservation of
   all required answers and motivation. No need to choose a production
   threshold, chunk size, voting policy or provider contract to decide
   this build order. [#423](../stability/README.md) found no qualifying
   voting fix. Three votes cost 2.47 times as much and reproduced
   21.4% versus 21.9% of warning cells. A chunked prompt would need a fresh boundary test.

### What would change the decision

For detection, freeze the first need, rule, reader and acceptable
evidence spans before showing any candidate or edit. Score exact
location and correct reason jointly. Report confirmed precision,
unresolved judgments, recall by language, early misses, false alarms
on clean and informed controls, stability and cost per diagnosis.
Count later resolutions separately. Compare the same external writer
with and without findings on matched tasks to estimate added value.

For end-to-end use retain the [full promotion procedure](../../METHODOLOGY.md).
Predeclare the benefit, stability, D9 volume and false-alarm
limits, latency and cost. Compare shipped settings, candidate and both
direct baselines under identical constraints on fresh shortcut-screened
EN/RU topics. Run three uncached passes and two blind edit reviews.
Require zero confirmed harm, at least 50% useful recall for gap and cut
tasks per language, 75% for shortening, and at least 50% helpful share
with adequate support. Require the recall guard and a favorable paired
95% interval for the primary benefit. Follow the dispute and small-sample
rules. No pooling across rules or languages.

Replay [D9](../d9-direct-vs-iterative/README.md) and protected examples
as regressions. Coverage, overlapping lines and agreement across runs
cannot establish useful edits. The new controlled panels measure specific
contrasts under AI judgment. Retire them from selection. The existing
independent observations in #441 concern comprehension on English text
and cannot validate author acceptance or these eleven routes. Human
calibration remains a later phase. No recruitment or deployment here.

### Reproduce the screen counts

From this directory with project dependencies installed, run the following
at this revision. The audit checks the recorded CLI output on 168 positive
readings. The last four columns count readings, access, proposals and
deliveries respectively.

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python screen422.py | diff -u screen.txt -
```
