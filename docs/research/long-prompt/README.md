# Does a structured request help on whole guides?

[Decision #422](https://github.com/kmmbvnr/brainlint/issues/422) · [Protocol](protocol.md) ·
[Sources and licenses](sources.md) · [Results](tables.md) · [Frozen code](long422.py)

**Inconclusive about the rules.** A asked an open question. B asked
for “the first place” («первое место»). Scoring both on recall of all
marked needs confounds structured criteria with how many problems the
model was asked to find. The frozen numerical gate was missed. A fair
test is still needed before a build. Product work stays on hold.

| Findings per complete reading | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | 0 | 1 | 0 | 1 | 3 | 3 | 2 | 12 |
| B | 3 | 7 | 4 | 2 | 4 | 1 | 0 | 0 | 2 |

B responses explicitly said “Это первое место, где…” (ru4, run 3)
and “This is the first place…” (en4, run 1, intact item in an incomplete
response). B matched as many marked needs with 2.6 times fewer messages.
This is a reason to test equal priority budgets separately. It does
not establish better prioritization. C rejected one bad anchor
and left both harmful actions in place. The condition for a help-only
cold start was not met. No such test ran. Real-host usability, multiple
profiles and the value of CI remain open.

| One request per guide per run | Complete | Messages | Correct diagnoses | Useful actions | Shared needs recovered | Mean recall | Harmful actions |
|---|---:|---:|---:|---:|---:|---:|---:|
| A Ordinary reader question | 22/24 | 149 | 58 | 53 (35.6%) | 15/63 | 25.35% | 1 |
| B Structured terms and premises | 23/24 | 58 | 34 | 30 (51.7%) | 15/63 | 19.10% | 2 |
| C Same B responses after validation | 23/24 | 57 | 34 | 30 (52.6%) | 15/63 | 19.10% | 2 |

## Why the totals tie but recall falls

The primary endpoint gives every document equal weight. For each
document divide jointly useful mapped hits by three times its shared
needs, then average the eight fractions. B lost two hits on Redux
(one need repeated three times) and gained two on React (four needs
repeated three times). It tied on the other six documents. The result
was **−6.25 percentage points** for B minus A and C minus A, with
a paired 95% interval from −22.92 to +4.17. English went from 39.58%
to 22.92%, Russian from 11.11% to 15.28%. Eight guides and only two
nonzero paired differences make this a fragile estimate. It does not
establish that ordinary prompts generally win.

The owner required +10 points with a positive lower bound, no loss
of useful share and zero jointly harmful instructions. Only the share
condition cleared. Diagnosis precision also improved from 58/149
(38.9%) to 34/58 (58.6%). Incomplete replies independently block a
pass. On the two targeted relations together both recovered 8/42
opportunities. B found 2/15 term gaps and 6/27 premise gaps, A found
1/15 and 7/27. Each also recovered seven other needs.

## What the validator contributed

The validator checks a unique exact substring on the claimed physical
line and calculates half-open Unicode offsets in the supplied text.
On B it rejected one Django quote assigned to the preceding line.
On A it rejected that same mismatch and a quote spanning two lines.
No rejected message was jointly useful. All retained spans round-trip
exactly, but a valid quote can refer to a different point from the
first difficulty. B had 11 exact first-line matches among 15 hits, A
had five. Validation changed neither count and caught no harmful advice.

For example, a B suggestion on the Vue guide asserted that state stays
with the parent. The judges objected to generalizing the example.
Both judges also flagged a ProseMirror replacement constraint in B
and an overbroad Redux rendering claim in A. These are judgments of
the proposed actions. No author actually applied changes. In a local
timing check, validating all 58 B messages took about 2.3 ms per batch
(median of three sets of ten in-memory runs). No model calls or repairs.
This excludes host startup, file exchange and user effort.

## A possible prioritization effect

In a post-hoc comparison of the 21 complete pairs, A produced 50 useful
actions and B 28. Keeping only the first min(count A, count B) messages
of each pair in returned order left 53 messages per arm. B then had
28 useful actions versus 24 and matched 14 needs versus three. The two
harmful B instructions remained. Selection depends on both responses
and returned order may reflect position. This cannot replace the
frozen comparison. If reconsidering the prompt, predeclare a fixed
small attention budget, ask both arms for their highest-priority items
and test on new material. Do not infer a benefit from a CLI.

## Reading and measurement limits

- Eight different complete source pages from distinct projects, 310–663
  lines. Four EN and four RU. Some projects also contributed different
  pages to #470. Source markup, examples, missing media and unrendered
  content limit transfer. Words are whitespace-separated tokens including
  code. No links were followed by readers. No claims about books.
- Only role and goal were supplied. Both arms received the same text,
  array format and maximum of eight messages. A is a simple question
  with formatting requirements. B explicitly asks for the first place
  a gap blocks the goal. This wording may favor short lists. B produced
  seven singletons and three empty lists. A reached eight in 12 runs.
  The comparison combines focus, instructions and wording. It cannot
  identify their individual effects. Both arms used the same model,
  low effort and per-call cost limit. No supplied beliefs.
- Two isolated AI readers in different document orders marked 25 and
  34 difficulties. All eight guides had common marks. Their 21 common
  physical locations include five terms, nine steps and seven others.
  The 63 opportunities repeat those locations. Each reader also marked
  a clean range per document. Both arms emitted two messages on the
  intersection of these ranges. The small, partial key misses plausible
  difficulties, so score all actionable diagnoses separately.
- The same readers independently linked shuffled opaque proposal IDs
  to the common needs using the physical line and reason alone. They
  agreed on 208/210 assignments, mapping 51 jointly. A different line
  can describe the same problem. Exact requires the original line too.
  One need receives at most one hit per run. Zero means no agreed match.
- Luna and Astra received 29 independently shuffled batches each, with
  the full guide, profile and up to eight findings per call. Each
  evaluated all 210 unique findings once. No arm, key or model IDs.
  Style may leak origin. The two judges share a model family. Neither
  belongs to the Claude reader family. Joint useful credit requires
  need, correct diagnosis and usefulness plus two negative harm votes.
  Harm requires two affirmative votes. OneHarm counts a unilateral
  warning. Uncertain includes disagreements. Category disagreement is
  reported separately. These are AI proxies without human calibration.
- Three incomplete assignments remain in the denominator with zero
  delivered benefit. One A response had malformed JSON. One A and
  one B response omitted required fields. No reader was rerun. The
  predeclared parser stopped the initial queue, which resumed on missing
  files only. The [recovery adapter](recovery422.py) kept three intact
  objects from failed arrays for blinded sensitivity, without repairing
  the text. They changed neither useful counts nor hits. Frozen hashes
  cover the original protocol. The adapter is a disclosed later addition.
- Claude Code 2.1.346 with claude-sonnet-5-5 ran in separate temporary
  directories without built-in tools, project settings or author chat.
  All 48 requests fit the reported context window. The actual requests
  and outputs are archived. No input truncation was requested. This
  isolated research setup does not test startup from help alone.

## Accounting and replay

A cost $1.095607, B $1.142782. Judging and quota probes added $3.844796.
Total $6.083185 against the combined $35 limit. Claude costs use reported
usage including cache activity. The [API meter](../matched-gaps/meter.py)
rates include full input and cache writes. Times sum worker seconds
under concurrency. Independent marking sessions are outside this meter.

From this directory with repository dependencies installed, run offline:

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c freeze.sha256
python replaylong.py
python -m pytest -q .
```

The tests unpack the [archive](observations.jsonl.gz) into a temporary
directory, check prompts, identities, costs and masked votes, and
regenerate the tables exactly. No network access. Retire these documents
from future selection.
