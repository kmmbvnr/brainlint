# Optional notices for explanations that arrive shortly afterwards

[Scope](https://github.com/kmmbvnr/brainlint/issues/453) · [Precommitment](protocol.md) ·
[Tables](tables.md) · [Gate trace](losses.json)

## Evaluation and decision

**This final gate cannot support a reliable pause notice.** The experiment
does not establish whether authors would benefit from notices based
on a genuine first reading. The 576 live readings produced eight notices, none with
a move. Two independent AI judges agreed on six helpful observations
and two harmful ones. A false interruption on a natural introduction
would disrupt a valid sequence. Another notice misidentified a sentence
about a key tag as the point needing an explanation of a colour rule.
All explicit question controls stayed silent. The introduction miss
prevents a general claim of silence on deliberate setups. No deployed
benefit or human response was measured.

Only two notices met the predeclared exact rule, pause and repair test,
both LOD002. Each language got 1/24 on that rule and 0/24 on each
other rule. All six helpful notices located a pause at line two and
an explanation at line four. Four carried another label. The label
is visible to users but was hidden for judging the text of the notice.
No next-sentence positive received a helpful notice. No family reaches
the recall floor. Zero-width intervals from repeated silence carry
little information.

The distinction between a withdrawal and a pause that passes all other
checks matters. All 48 primary premise targets were withdrawn near a
later explanation. Of those, 46 failed the blocker check and 40 failed
the soundness check, with overlap. Only two reached optional verification.
Of 16 term withdrawals at the target none qualified and of five reference
withdrawals one qualified. The [exploratory replay](trace453.py)
counts failures under the original target label. Lowering these checks
would change the authorized behavior.

### The final gate already knows the answer

[Matched replay](hindsight453.py) · [Gate means by topic](hindsight.txt)

The same request contains the following sentences, the blocker question
and the soundness check. Even a reader who was blocked at first can
look unblocked once the explanation is visible. Requiring the immediate
resolution question to be the only veto therefore excludes much of
the phenomenon we wanted to measure.

| Rule | Explanation follows | At gate / readings | Mean blocker | Pass blocker | Pass soundness |
|---|---|---|---|---|---|
| LOD002 | No | 45/48 | 0.744 | 45/45 | 44/45 |
| LOD002 | Yes | 46/48 | 0.068 | 3/46 | 5/46 |
| LOD003 | No | 12/48 | 0.689 | 10/12 | — |
| LOD003 | Yes | 14/48 | 0.121 | 2/14 | — |
| MIS001 | No | 24/24 | 0.576 | 15/24 | — |
| MIS001 | Yes | 24/24 | 0.122 | 1/24 | — |

These are retired #438 and #463 recordings. Compare the same profile
and prefix through the target, with or without the next explanation.
#438 includes both uninformed profiles and three runs. The blocker
threshold is 0.30 for premises and terms, 0.50 for misconceptions.
The mean is conditional on a candidate reaching the gate. Individual
proposals can differ. Where both conditions reached it, mean blocker
scores fell in all eight premise topics, four term topics and eight
misconception topics. MIS001 is a cross-check outside the feature.
This is descriptive evidence of sensitivity to later context. A low
retrospective score cannot establish a weak initial finding.

A different experiment would record difficulty before showing later
sentences, then check resolution and the usefulness of moving text
separately. Six helpful notices among eight selected observations
justify keeping that question open. They cannot estimate the utility
of recovering all the excluded pauses.

### Moves and controls

The original ballots assessed only what the CLI displayed. There were
no proposed moves to apply. In a separate exploratory exercise after
the main ballots, the same judges physically moved the indicated sentence
for all seven unique observations. They agreed on six improvements
and one regression. Moving a direction ahead of the introduction to
the pattern put its term before its definition. This includes a harmful
case, despite the existence of an apparently related later sentence.
The extra exercise does not establish the safety or recall of the
unexercised live move branch. Offline tests exercise both branches.

Eight new topics per primary rule, four per language, use the six
conditions in [the protocol](protocol.md). Before live use both judges
matched 8/8 term and 6/8 reference pauses. Both missed one reference
and one judge missed another. Both matched 8/8 new inference pauses.
The original procedural sample yielded 0/8 joint premise matches
and remains separate. First-reading ballots reuse identical prefixes.
The [shortcut screen](screen.txt) peaked at 59.375% for length, position,
profile or their combination. File order perfectly predicts condition
but is hidden from the reader, as are case IDs and filenames. Workers
received shuffled jobs and each request used one passage only.

Each table row for a target family includes 72 readings and 360
sentences. Joint is exact useful on the subset with a shared initial
pause. Controls counts notices anywhere on a control. Good includes
helpful observations regardless of label. Unneeded excludes joint
harm. The paired comparison to disabled uses zero notices on the same
texts and samples entire topics within each language. Worker time
includes parallel overlap. Of 3,936 calls costing at most $0.4241249,
13 additional checks took about 5.8 summed seconds and $0.0012. All
recordings replayed on and off with identical ordinary diagnostics,
exit status, reader outcomes, signals, events and load. The off replay
does not estimate the latency of an independent live baseline.

## Archived prototype

The owner chose to retain only the study. The CLI has no new setting.
The following configuration belongs exclusively to the [archived
prototype](prototype.patch) used for this experiment.

```yaml
llm:
  resolution_notices: true
```

It defaults to false. A notice is informational and points to the
sentence where the reader pauses and the sentence that explains it.
A move refers only to relocating the existing sentence intact. With
insufficient evidence for a safe move, the notice has no suggested edit.
An info-only pause leaves the exit code unchanged. Ordinary diagnostics
continue to determine the exit status. In JSON look for
`metrics.resolution_notice`, `resolution_line`, `resolution_column`,
`resolution_span` and `edit`. For offline use record the opt-in check
first. A prior recording may lack the additional verification response.

## Implementation

The optional observer collects final gate answers for this document.
Consider only LOD002, LOD003 and REF001 withdrawals with a failed
immediate-resolution test. Exclude simultaneous failures or abstentions
on the blocker, prior coverage, premise soundness or term edit checks.
Suppress duplicate terms already reported in the same section. Questions
and colon lead-ins stay silent. An additional Decisions request checks
whether the reader actually needs the connection at that point and
which of the following two sentences provides it. The verification
must select a unique sentence. Code alone cannot provide a location.
A separate predicate asks whether moving the entire sentence preserves
meaning and order. Keep uncertain moves and table moves out of advice.
No additional calls are made with the setting off.

## Offline reproduction

At this revision with project dependencies installed, run the following
from this directory. The script copies the source and tests to a temporary
directory, applies the frozen study patch there and verifies its hashes.
It regenerates the screen and tables, replays all recordings with the
option on and off and runs the 19 experimental CLI tests. The separate
hindsight audit uses the unmodified CLI. No API calls are required.

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python reproduce453.py
python hindsight453.py | diff -u hindsight.txt -
python -m pytest -q test_pauses453.py
```
