# #438 Controlled reading gaps

The experiment tests which missing premises (LOD002) and undefined terms
(LOD003) block a specific reader. These AI judgments have no human calibration.
[Protocol](protocol.md) · [Issue](https://github.com/kmmbvnr/brainlint/issues/438)
· [Design decision](https://github.com/kmmbvnr/brainlint/issues/422)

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
