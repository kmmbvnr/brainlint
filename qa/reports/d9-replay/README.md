# Full-document D9 regression after the table and inference changes

On the same twelve articles and recorded extractions, the number of harmful edit suggestions fell from **52 to 13**. The same **two of 32 labeled reader difficulties** received actionable advice. A writer who tried only the first suggestion would still get useful advice in one article, unnecessary advice in seven and harmful advice in four. The improvement chiefly preserves lookup tables. The nineteen missing-definition marks remain unanswered.

| Outcome | Initial efb0d31 | Integrated 15e0fb7 |
|---|---:|---:|
| Ordinary warnings | 359 | 334 |
| Useful / unnecessary / harmful / duplicate | 21 / 281 / 52 / 5 | 22 / 293 / 13 / 6 |
| Exact rule and primary line | 1/32 | 1/32 |
| Narrow source overlap | 14/34 | 14/34 |
| Action addressing the marked reader question | 2/32 | 2/32 |
| Protected passages compatible with all edits | 12/12 | 11/12 |
| Quiet documents | 0 | 0 |

The 14 overlaps use the evidence quotation in the primary warning. None needed the line fallback. Exact matches are 1/26 and actionable matches 2/26 if the six disabled RED002 marks are excluded. The two unmapped questions are still visible and unanswered. The two useful marked edits remain the English Airlint module responsibilities (LOD001, L64) and the composite-index ordering explanation (MIS001 on a LOD002 mark, L74). The latter article now has a helpful new request at L31 to define WHERE for an ORM user. It addresses an additional need outside the frozen marks.

## What changed for a writer

- **Removed edits.** Of 48 absent warnings, the original independent review judged 45 harmful and three unnecessary. The change at 807c7b5 removed 39 primary RED001 findings, including linked module names, rule identifiers and table headers. The tables remain usable as reference material if the writer follows the new advice.
- **Changed edits.** Of 73 paired outputs with changed JSON, four are currently helpful, 65 unnecessary, three harmful and one duplicate. Three previously unnecessary requests became harmful relocation instructions. In the event-loop tutorial at L43, moving L50 would remove the second step from a four-step scheduler sequence. The reader would still need to know whether their HTTP call is awaitable. In Russian Astra at L66, the suggestion moves an explanation ahead of the two questions that frame it. In Russian Luna at L53, it moves material from L133 even though L53 already states that a registered rule can lack an implementation. L133 explains why a recorded signal can nevertheless exercise reporting. Following this last edit would damage a designated keep passage.
- **New edits.** Of 23 additions, one is helpful, 19 are unnecessary and three are harmful. The harmful additions interrupt a review checklist, an assessment of reader evidence or the ORM example to answer earlier introductions. Several newly phrased questions already have answers in the table, code or list that immediately follows.
- **Unresolved original needs.** The reader asking what a phoneme is at L25 in English Astra still gets advice about the purpose of the pipeline. Russian Terra’s question about later resolution of a prefix-only signal still receives advice about introducing concepts in sequence. Overlap with the right text has not given the author the missing relation.

In this QA judgment, 306/334 suggestions are unnecessary or harmful and 312/334 include those plus duplicates. These are bounds on advice judged non-useful in the evaluated documents. They do not estimate field precision. There were 20 useful current suggestions beyond the two original actionable pairings. Each result represents a simulated reader/author judgment on previously evaluated articles.

## Denominators

| Mark | Number | Exact | Overlap | Actionable |
|---|---:|---:|---:|---:|
| LOD003 | 19 | 0 | 10 | 0 |
| RED002, disabled | 6 | 0 | 0 | 0 |
| LOD002 | 3 | 0 | 2 | 1 |
| LOD001 | 2 | 1 | 1 | 1 |
| RED001 | 1 | 0 | 1 | 0 |
| REF001 | 1 | 0 | 0 | 0 |
| Unmapped | 2 | — | 0 | 0 |
| English | 15 labeled + 1 unmapped | 1 | 9 | 2 |
| Russian | 17 labeled + 1 unmapped | 0 | 5 | 0 |

[Marks and current one-to-one warning indices](marks.csv) cover all 34 reader questions. The [warning diff](warning-diff.csv) records every original/current verdict and the editorial reason. The [first actions and keeps](first-and-keeps.csv) record each current first message and the inspection of the protected material.

## Runtime history and reproduction

| Runtime | Warnings | Delta from preceding listed stage |
|---|---:|---|
| efb0d31 | 359 | Original #261 records and exact ordered diagnostic objects reproduced |
| 056edc2 | 359 | 32 changed objects |
| 118acd8 | 373 | 23 added, 9 removed, 40 changed |
| 9d0fff5 | 373 | All unchanged |
| 807c7b5 | 334 | 39 removed, one surviving LOD003 lost secondary RED001 metadata |
| 9562eca | 334 | 28 changed objects |
| 15e0fb7 | 334 | All unchanged |

The four totals for comparison of initial to current are 238 identical objects, 73 changed, 23 added and 48 removed. Pairing requires identical rule, source offsets and affected persona IDs. QA reused ratings for the 238 identical objects, read the 73 changed and 23 new outputs in article context, and rechecked all first actions, marks and keeps against the [original protocol](../d9-evaluation/protocol.md). A change in secondary metadata alone can retain the same editorial judgment. QA independently replayed the current twelve articles and compared every ordered diagnostic object with the engineering run.

From the repository root in its locked Python environment, use a fresh temporary directory. This replays seven revisions using their own source code and the original #261 recordings and configs. It needs no key, makes no model calls, and verifies each original source hash and the archived baseline diagnostics.

```sh
D9=$(mktemp -d)
.venv/bin/python qa/reports/d9-replay/replay.py "$D9"
.venv/bin/python qa/reports/d9-replay/verify.py "$D9"
```

The output directory holds the full ordinary CLI JSON for each article and revision, a row diff and stage counts. CSV warning numbers are one-based within each revision and document. The study measures changes downstream of the fixed extractions. A fresh extractor could supply different observations.
