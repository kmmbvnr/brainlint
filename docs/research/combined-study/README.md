# Does a guided review improve on one request?

[Study #470](https://github.com/kmmbvnr/brainlint/issues/470) · [Frozen plan](protocol.md) · [Guide excerpts and licenses](sources.md)

## Decision

**Use a single strong-model reading as the baseline for v1.** Keep the
owner's local CLI for input preparation, exact source checks, replay
and reporting. Do not make the tested multi-pass procedure mandatory.
On the same model it lost seven documents, tied one and won none on
the primary outcome. Even before checking, splitting the review did
not demonstrate a gain. Treat additional passes as separate hypotheses.
No arm is safe to promote under [#437](../../METHODOLOGY.md).

[Full results](tables.md) · [Needs, disagreements and worst runs](details.md) ·
[Trial archive](observations.jsonl.gz) · [Frozen inputs](run.sha256)

| Method | Completed / 48 | Messages | Correct diagnoses | Useful instructions | Useful lines | Marked needs / 51 | Harmful edits | USD | Worker seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A Shipped Luna CLI | 48 | 35 | 17 | 16 | 10 | 1 | 2 | 0.118 | 549 |
| B One Sonnet request | 48 | 48 | 40 | 38 | 30 | 27 | 0 | 0.542 | 345 |
| C Guided Sonnet | 48 | 45 | 31 | 27 | 17 | 14 | 0 | 2.569 | 1,211 |
| D Guided Haiku | 41 | 24 | 18 | 15 | 11 | 7 | 2 | 0.149 | 1,182 |

### What the comparisons answer

- **C against B.** The primary difference in jointly useful distinct
  lines per assigned reading was −0.271 (paired 95% interval −0.438
  to −0.146). The guided host cost 4.7 times as much and took 3.5
  times the summed worker time. It found fewer marked needs in English
  (7/24 versus 9/24) and Russian (7/27 versus 18/27). Both judges
  individually preferred B by useful counts. This result also holds
  directionally for diagnosis and instruction, independently scored
  on the same proposals. B used the same rules, profile and output
  fields in one structured prompt. It was not a generic clarity prompt.
- **C against A.** Guided Sonnet matched more marked needs and returned
  seven more useful lines. The benefit difference was +0.146 per
  reading (−0.125 to +0.375). A also produced no informed messages
  versus eight for C and cost less. A changes model and method together.
  The guide did not establish a reliable benefit over the shipped CLI.
- **D against C.** Haiku saved money but lost 0.125 useful lines per
  assigned reading (−0.229 to −0.042). Two harmful edits concerned
  Pydantic conversion. Seven unfinished reviews count for zero benefit.
  These missing results preclude a clean quality comparison among
  completed reviews. The cheap route fails as a replacement.
- **Passes.** C's reading pass matched 11 needs and contributed 17
  useful lines. The independent term pass matched three additional
  needs and contributed ten useful lines. Two lines overlapped, leaving
  25 distinct useful lines before checking. The checker removed nine
  proposals including seven accepted diagnoses. It kept 14 keyed matches
  but left only 17 useful lines. The difference from 25 to 17 includes
  edits changed or withheld on retained diagnoses. Do not interpret
  seven dropped diagnoses as seven distinct lost needs. In all three
  FastAPI runs it assumed earlier sections had defined a term without
  evidence in the supplied profile or excerpt. D's passes matched seven
  and one need respectively before checking, seven in the delivered
  output. D's four proposals in incomplete sessions never reached a verdict.
  Pass counts are descriptive. Different context and task instructions
  changed together.

### What to keep for each rule

- **Terms.** The guided term pass had 13 accepted diagnoses among 15
  alerts before checking. All three of its exact matches came from
  lines where readers disagreed about the relation. On the three
  unanimously classified term needs repeated three times, B found two,
  C none. Test the first-use line separately from a plausible gloss
  somewhere else. Keep the earlier #460 screen regression.
- **Premises.** C delivered two confirmed diagnoses in 14 proposals
  under this label, B seven in 11. Require a specific unsupported
  transition. Avoid guessing what an omitted chapter taught.
- **Beliefs.** B matched 15/24 agreed conflict opportunities versus
  7/24 for C. Every new-reader profile had an explicit belief. This
  sample gives extra weight to misconception detection. Broader gains
  on readers without supplied beliefs remain unknown.
- **References.** C found the only agreed reference need three times
  and B twice. One example cannot choose a method. Keep an explicit
  anchor check and do not infer superiority.
- **Other warnings.** Only the legacy arm emitted a repetition warning.
  This test cannot select detection methods for the other seven rules.

### How to read the numbers

Eight distinct projects supplied short contiguous documentation extracts,
four per language. They include markup, snippets and unresolved build
directives. Some apparent gaps may disappear in rendered guides. Each
profile was read three times. The 51 opportunities are repeats of 17
lines, all for new readers. Two isolated AI readers marked 19 and 18
needs before the experiment. They independently classified their
marks before matching. They agreed on 15 types. They matched masked
reasons to the needs at the same physical line, agreeing on 68/71
cases and accepting 60 jointly. Both judges must also accept the diagnosis.
A correct observation outside the key still counts as a diagnosis.
All repeated readings of a document travel together in the bootstrap.
The key is partial and exact locations penalize nearby valid observations.
There were no new human observations.

Luna and Astra judged each of 190 unique proposals once each in 37
independently shuffled packets per judge. No substitutions or missing
ballots. Both belong to a different family from the Claude readers,
but share a family with each other and the CLI. They saw the profile,
document, line, reason, instruction, constraints and candidate edit
together. They did not see the arm, proposed rule, key or model name.
Style and missing constraints can reveal origin. A uses legacy advice
as both instruction and edit. B, C and D separate them. Scoring separate
fields does not make the judgments statistically independent.

In the tables, **instruction** requires a correct diagnosis and two
useful votes. **Unneeded** and **danger** count joint instruction
judgments. **Useful**, **needless** and **harm** refer to edits. **Benefit**
credits one useful edit per line in a reading. **Found** requires the
same underlying difficulty on the keyed line. **Fixed** requires a useful
edit there too. Reader-level type tables group the key independently
of the proposed labels. Later −1 indicates disagreement on resolution.
Stable and ever count reader-lines flagged in all or any of three runs.
Informed messages are burden measures, not automatically false alarms.

The extra tables count individual judges' useful votes, joint useful
lines (low) and a permissive sensitivity adding disputed actions except
joint harm and agreed needless actions (high). These ranges overlap
for B and C. OneHarm and oneDanger count unilateral harm flags.
FirstOK counts readings with a useful first message and earlyHarm
counts those with harm before any useful suggestion in returned order.
B had two jointly harmful instructions and C one, even though neither
had a jointly harmful edit. Six B and five C edits had a unilateral
harm vote. Do not automate compliance.

### Host checks and accounting

Claude Code 2.1.346 used claude-sonnet-5-5 for B and C and
claude-haiku-5-5 for D, all at low effort. The offline tool split each
guide at the blank line nearest the midpoint. Within a part the reader
could see later sentences. The checker saw the entire excerpt and could
still make mistakes about resolution. This does not validate #467.
The bridge exposed no direct source-reading tool. No direct document
openings or permission denials were observed. All C passes completed.
D stopped once in reading, four times in terms and twice in checking.
See the incomplete-attempt table for every case. A skipped checker
when no finding exists is normal. The adapter, prompt versions, exact
replies and frozen scoring code are preserved. CLI recordings replay
without the provider. The partial checkpoint and final run use the same
freeze. Only the remaining 65 assignments ran after resumption.

Model-reported host costs include cache reads and writes. API costs use
the conservative [study meter](../matched-gaps/meter.py). Tokens include
reported cache activity for Claude. Time sums worker durations under
parallel load, including process startup. It excludes waiting in the
queue. Arms cost $3.378061 in total, judging $2.347049, probes and
development $0.063070. Total $5.788180 under the $45 cap. The two
earlier host checks of $0.002687 were already reserved in #442.
Unmetered marking sessions are excluded. This is an estimate.

## Trying the offline tool

In a fresh directory use Python 3.12+ and a UTF-8 text file. Supply a
JSON object with goal, prior and belief strings. Leave belief empty if
none is known. Use a new directory per reading. No credentials required.

```sh
python /path/to/guide.py start text.md reader.json
python /path/to/guide.py answer reply.json
python /path/to/guide.py report
```

Each answer is the JSON array requested on the preceding turn. Repeat
the middle command until done. A rejected answer leaves the previous
state intact. Exit codes for report are 0 for no unresolved warnings,
1 for unresolved warnings, 2 for a failed or incomplete review. The
record in reading.json includes trial edits for scoring. The report
returns the reader's difficulty and instructions for an external writer.
Keep the record with the same privacy as the source.

## What the host controls

Claude Code gets only the command `brainlint start` in each guided pass.
The study runner launches an isolated CLI agent for each pass, in a
temporary working directory, with no built-in tools, slash commands,
project settings or prior conversation. Its only tool is a stdio bridge
to the same offline state machine. The reader calls it directly with
start and answer. The bridge cannot open arbitrary files or fetch URLs.
The parent schedules handoffs and reads saved results. The agent must
itself submit the replies and continue through the reading parts.
This tests command-only initiation in a configured host. Discovering
or configuring the tool from scratch is outside the trial.

The host supplies its own runtime framing and tool descriptions.
The archive records visible inputs, exchanges and replies, not opaque
provider context. No hidden reasoning is requested. Without subagents,
a user can run the offline commands, validate replies and produce the
report. Reusing an author conversation would compromise isolation.
An external writer supplies trial edits. The script never rewrites a file.

## Offline checks

From this directory with repository dependencies installed:

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c run.sha256
python audit470.py
python -m pytest -q .
```
