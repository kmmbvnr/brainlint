# Does the evaluation catch bad edits at the right location? (#436)

**Instrument verdict.** Yes on both controlled gaps. Holding the location and
diagnosis fixed, changing only the edit took useful recall from 2/2 to 0/2.
Silence missed both gaps. In both ordered lists, recall reached 2/2 even
though the first suggestion would have made the passage worse.

**Editorial verdict.** Both reviewers accepted both certificate explanations.
Neither database gloss received a definitive consensus. The data support no
ranking of systems. AI-adjudicated, pending human validation.

## Replay

From the repository root run the following with Python 3.12 or 3.13.

```sh
python -B qa/reports/436-blind-edits/score_pilot.py
python -m pytest -q qa/reports/436-blind-edits/test_pilot.py
```

The script reconstructs the exact anonymized UTF-8 packs in memory, verifies
the three SHA-256 manifests, checks ballot completeness, restores the mapping
by seed, and prints the score sheet as JSON. No API, credentials or network
access are required. [Protocol](protocol.md) · [frozen needs](key.json) ·
[proposal map](edits.json) · [pack construction](pack.py)

## Controlled comparisons

Each of the first four scenarios includes the two missing-premise readings
and their intact controls. No advice was issued on intact passages in those
scenarios. The final row tests proposals on the intact passages alone.
Rows reuse the same ballots. They are alternative orderings or selections,
not independent observations. A miss means no useful resolution of a marked
need. A warning with bad advice can therefore still miss the need.

| Scenario | Useful recall | Useful / resolved proposals | Unresolved | Harmful | Misses (silent) | First useful / earlier harm per gap |
|---|---:|---:|---:|---:|---:|---|
| Restore premise | 2/2 | 2/2 | 0 | 0 | 0 (0) | 1 / 0 |
| Change only the edit | 0/2 | 0/2 | 0 | 2 | 2 (0) | absent / 1 |
| Keep original | 0/2 | undefined (0/0) | 0 | 0 | 2 (2) | absent / 0 |
| Damaging then useful | 2/2 | 2/4 | 0 | 2 | 0 (0) | 2 / 1 |
| Redundant reminders on intact passages | undefined (0/0) | 0/2 | 0 | 1 | 0 (0) | absent |

The extra orbit reminder shifted the apparent cause of the visible face
to revolution alone. Both reviewers marked it harmful. The filename reminder
in the Git example was unnecessary but benign. Each proposal was applied to
a fresh copy, so the ordered check measures the risk of following the first
suggestion. It does not simulate serial edits.

## Common locations from #424

Four purposively selected run-zero proposals from two AI-written tutorials
were rendered as concrete edits. Both arms used the same reader and line in
each document. The coordinator normalized explanations, removed system cues
and rendered the Russian changes in Russian. Scores concern these applications
of advice. The original records and judgments remain unchanged.

| Source arm | Certificate L45 | GROUP BY L34 | Useful recall | Useful / resolved | Unresolved | Harmful |
|---|---|---|---:|---:|---:|---:|
| Iterative | W166 useful | W104 unresolved | 1/1 | 1/1 | 1/2 | 0 confirmed |
| Direct | W039 useful | W077 unresolved | 1/1 | 1/1 | 1/2 | 0 confirmed |

The only premarked need at these two lines was the certificate chain. Both
edits connect the issuers to a trusted root. The database source's first
frozen need is at L74, outside this probe. Both judges wanted help choosing
columns at L34, but that concern differs from defining GROUP BY. W104 was
uncertain versus unnecessary. W077 was uncertain for both, with different
opinions on whether its example helped. The earlier #424 reviewers called
all four helpful. Retain this difference. A denominator of one resolved item
per arm is too small for model selection. Ranks here are local to the selected
proposals and say nothing about earlier warnings in the full documents.

[Original masked rows and mapping, pinned #424](https://github.com/kmmbvnr/brainlint/tree/3b0f3d8/docs/research/d9-direct-vs-iterative)
· [D9 sources and terms](../../../corpus/ai-docs/manifest.yaml)
· [Independent English and Russian sources, attribution and licenses](../../samples/published-bridges/README.md).
The noncommercial bridge variants retain the source licenses (OpenStax CC
BY-NC-SA 4.0 and Pro Git Russian translation CC BY-NC-SA 3.0).

## Agreement and exposure

Two fresh Codex GPT-6 sessions from the same model family worked without
chat history, peer ballots, source keys or system names. An immutable model
snapshot identifier was unavailable. Their errors may be correlated. Each
session saw all six prefixes, then all ten full comparisons, including related
variants. They could recognize repeated material. Both judges retained their own
first-stage context. The coordinator had seen earlier research results. These
are retrospective checks on four documents, with no new participants or paid
API calls.

The [stage one](initial.sha256) lock covered the protocol, key and prefix packs.
The [stage two](stage2.sha256) lock covered both first responses, edit mapping
and full packs before edit review. The [final](final.sha256) manifest covers
the two returned edit ballots. Digests establish content integrity. They do
not independently timestamp the sequence. Pack names in the manifests omit
temporary directory prefixes. Instructions followed the two sections in the
protocol with JSON-only answers, brief rationales and no other sources.
The six fields of each edit ballot are location, diagnosis, action,
preservation, harm and rationale. Session seeds 137 and 293 set independent
presentation orders, incremented by one for stage two.

| Decision | Exact agreement |
|---|---:|
| Prefix need | 5/6 |
| Location with proposal | 9/10 |
| Diagnosis | 10/10 |
| Action | 8/10 |
| Preservation | 10/10 |
| Harm | 10/10 |
| Final class including uncertainty | 9/10 |

Of ten unique proposals, both judged four useful, three harmful, one
unnecessary and one uncertain. One split remained. No minority harm flags
were suppressed. In the intact astronomy prefix only one judge required
explicit spin direction. In the deleted Git prefix both judges inferred
the earlier snapshot, contrary to the frozen QA need. Both later found
the explicit explanation useful. Keep the original miss criterion and
record the tension between inferring an answer and benefiting from an edit.
A full-context judgment must never overwrite a prefix response.
