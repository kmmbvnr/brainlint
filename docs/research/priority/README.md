# Does Brainlint put more useful problems first?

**Neither comparison passed.** The earlier 14 versus 3 observation did
not hold up as a general advantage for direct review. With the same
three slots, ordinary review scored 0.5102 and structured review 0.4778.
Selection from a shared list looks more promising, but the interval
includes zero and two ordinary rankings contained invalid IDs.
Keep the CLI on hold. This study cannot establish equivalence either.

| Task | Ordinary | Structured | Structured minus ordinary | Adjusted interval |
|---|---:|---:|---:|---:|
| Find and order, B vs A | 0.5102 | 0.4778 | −0.0324 | [−0.1585, +0.1029] |
| Rank the same list, C vs D | 0.4570 | 0.5165 | +0.0594 | [−0.0016, +0.1228] |

Higher nDCG@3 is better. Values are rounded independently. The two
97.5% paired bootstrap intervals target simultaneous 95% coverage.
Both lower bounds had to be positive for both claims to pass.
Each claim was assessed separately. [Per-page and reader results](tables.md)
show how much the language split matters. B minus A averaged +0.046
in English and −0.110 in Russian. C minus D averaged +0.134 and −0.015.
Each language has only six pages. The apparent English advantage cannot
justify a language-specific recommendation.

In the shared pools, random order scored 0.2152 and the best achievable
order 0.6304. C and D chose the same three IDs in 11 of 36 comparisons,
in the same order six times. D returned [62,392,163] for en6 repeat 1
and [5,3,28] for ru1 repeat 2 (zero-based repeats, eight choices each).
The four out-of-range IDs received zero. A post hoc check omitting
both affected pairs but keeping equal document weights reduced the gap
to +0.0406 [−0.0181, +0.1020]. We did not convert line numbers into IDs.

Even on this panel the two-call route (pool plus C) scored only 0.0063
above ordinary direct review and cost roughly twice as much. That is
a descriptive comparison outside the two planned tests. If reconsidered,
compare both workflows directly on fresh documents, constrain IDs
identically and measure the gain per author review budget before
prototyping. No evidence here that a CLI adds value.

## What was compared

The [predeclared protocol](protocol.md) and [frozen code and inputs](freeze.sha256)
extend #422. The earlier 14 versus 3 observation in [#472](../long-prompt/)
used a cutoff chosen after seeing both outputs. Here the budget was three
from the outset. All arms could choose any relevant obstacle. The same
Sonnet model ran in separate temporary sessions with no tools.

- A and B generated and ordered problems directly. Both prompts requested
  the most important first. B added the Brainlint checklist. A gain here
  could come from discovery, ordering, advice quality or their combination.
- C and D selected up to three IDs from exactly the same shuffled list
  per repeat. A separate Sonnet call had generated up to eight candidates.
  Only C added the checklist. This isolates selection and ordering within
  that pool, including which three make the cut. Neither could edit advice.
- Random samples positions from that same pool. Oracle uses each reader's
  marks and judge votes to choose the best possible three. This optimistic
  bound is specific to the pool and does not constrain A or B.

The [12 pages](sources.md) include six English and six Russian guides.
Two Russian pages come from Yii. We resampled documents, so shared project
style could reduce effective independence. The [profiles](profiles.json)
give only role and goal. All 36 trials per arm count, but the interval uses
12 documents. We averaged repeats and both readers within each document.

## How to read the scores

The two isolated AI readers recorded 31 and 29 needs before collection.
They shared 23 exact source lines, with the same severity on 21. This
describes location overlap only. We scored each key separately, without
merging needs by line. Neither reader marked en3, so it gives all arms
zero regardless of valid new findings. On ru6 line 20 both wanted to
know how to display validation errors. Only one rated it a blocker.
The three opportunities to miss a critical need repeat this one example.

Readers mapped shuffled, anonymous findings back to their own marks.
Haiku and Luna separately saw the page, profile and masked proposals.
A need earns credit once if both judges find the instruction useful
and safe. Severity 1, 2 and 3 earn 1, 3 and 7 points. Later positions
receive less weight. Each score is divided by the best possible score
for the reader's original needs. An unmarked problem can be useful
without earning ranking credit. Matching alone ignores advice quality.
Neither metric measures how a human would act or how well another model
would write a fix.

## Completion and disagreements

| Request | Valid replies | Jointly useful / valid items | Confirmed harmful items | Estimated USD |
|---|---:|---:|---:|---:|
| A | 36/36 | 80/108 | 0 | 1.449700 |
| B | 36/36 | 82/106 | 0 | 1.502204 |
| P | 36/36 | 171/284 | 1 | 1.529652 |
| C | 36/36 | 80/108 | 0 | 1.415816 |
| D | 34/36 | 68/104 | 0 | 1.330874 |

B gave two comments twice. Four P lists had seven candidates. The
judges independently accepted 333 of 498 items together and rejected
52 together. Haiku alone accepted 68 and Luna alone 45. Both flagged
one harmful suggestion in the Pydantic pool (en6 repeat 0, line 85,
about ignored field settings). Neither ranking selected it. Another
four received a harm vote only from Haiku and nine only from Luna.
All arms covered the single critical need in every repeat. This is
weak evidence for safety.

Both readers matched a need for 138 items. Only reader 158 matched
29, only 943 matched four, neither matched 327. Counting matches alone
changes B minus A to +0.0236 and C minus D to +0.0439. This diagnostic
check shows why useful totals, recognition and ordered utility should
be reported separately. It does not attribute the gap to the writing
model. No rewritten text was generated.

## Cost and replay

Total $7.488333 against $15 including 60 complete ballots each from
Haiku ($0.191091) and Luna ($0.068996). Claude costs are host list-price
estimates. Luna uses full input plus cache writes and output at the
repository rates. Independent agent sessions are outside the meter.
During collection the host quota reset interrupted the batch after
20 generations. We archived 37 refusals with zero usage separately
using resume422.py and resumed after reset. No generated answer was
replaced. All 180 Sonnet calls with generated answers are included.

From this directory with the project environment active, replay offline.

```sh
shasum -a 256 -c freeze.sha256
python replaypriority.py
python -m pytest -q .
```

[Archived calls](calls.json.gz) contain the prompts, answers and usage.
[Trial scores](results.json) include one-based mark indices, with zero
for no credit. Replay checks the prompt and pool for each assigned call,
costs, complete masked ballots and both link files. The tests regenerate
the reported tables offline. Retire all 12 pages from future selection.
