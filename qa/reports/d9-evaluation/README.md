# Full-document D9 evaluation

A writer following the first suggestion would make a useful edit in one of twelve articles. Seven first suggestions added unnecessary explanation. Four would make the article worse. The CLI emitted 359 warnings across the twelve complete documents. Two addressed an original reader question, including one under a different rule. These are QA judgments made from the assigned reader's perspective. No human reader trial was conducted.

## What the writer would see

The database tutorial gives a composite index on `(user_id, status)`. At line 74 the reader knows the index contains both columns and cannot see why filtering only on status loses its advantage. MIS001 asks the author to explain the conflict with the expectation that column order makes no difference. A single sentence about grouping by user first would help. The CLI repeats the request twice. Its first suggestion in this article, at line 21, asks the writer to answer an introduction immediately followed by the SQL example.

The English Luna Airlint overview lists segmentation, pronunciation and timing in one entry at line 64. LOD001 locates the exact overloaded entry and asks the author to introduce the responsibilities in sequence. That earns an actionable match. The writer still has to supply the distinction between dictionary pronunciation and optional timing prediction. It is the ninth warning in the document.

All 19 frozen missing-definition marks were missed by LOD003. Other warnings overlapped ten of those marks. For example, at line 25 in the English Astra Airlint article, explaining the purpose of the backend inventory would still leave the reader unable to distinguish a phoneme from a syllable. In the event-loop tutorial, line 43 drew two warnings about waiting and blocking. Neither tells a developer how to recognize whether their HTTP client's method is awaitable.

The most damaging edit recurred in both languages. In the Russian Airlint file table at lines 59–67, the tool asks the writer to cut column headings and linked filenames such as `engine.py`. Doing so detaches the responsibilities from the modules a reviewer needs to find. In the English Terra Airlint checklist at lines 151–157, the reviewer is supposed to answer questions about their own change. Pre-answering those questions in the article turns a reusable checklist into a description of one hypothetical change.

## Frozen marks and full-document findings

Each metric pairs warnings with marks independently within its document. The source-overlap column uses the narrow quoted evidence in the warning. The action column requires advice addressing the original persona question at the marked passage. The two marks labeled `none` appear in the document totals. A rule match is undefined for them.

| Document / assigned persona | Marks | Warnings | Rule + line | Source overlap | Action | First warning and verdict |
|---|---:|---:|---:|---:|---:|---|
| airlint-reviewer-en-astra | 3 | 44 | 0 | 3 | 0 | RED001 L3, harmful |
| airlint-reviewer-en-luna | 5 | 43 | 1 | 3 | 1 | QUD001 L5, unnecessary |
| airlint-reviewer-en-terra | 3 | 43 | 0 | 1 | 0 | REF001 L3, unnecessary |
| airlint-reviewer-ru-luna | 5 | 39 | 0 | 3 | 0 | LOD001 L1, harmful |
| brainlint-reviewer-en-terra | 2 | 30 | 0 | 0 | 0 | QUD001 L7, unnecessary |
| brainlint-reviewer-ru-astra | 1 | 37 | 0 | 0 | 0 | RED001 L3, harmful |
| brainlint-reviewer-ru-luna | 5 | 44 | 0 | 1 | 0 | MIS001 L5, helpful |
| brainlint-reviewer-ru-terra | 3 | 36 | 0 | 1 | 0 | RED001 L3, harmful |
| tutorial-db-index-en-luna | 2 | 13 | 0 | 1 | 1 | QUD002 L21, unnecessary |
| tutorial-event-loop-en-terra | 1 | 11 | 0 | 1 | 0 | QUD001 L5, unnecessary |
| tutorial-git-rebase-ru-astra | 1 | 5 | 0 | 0 | 0 | QUD001 L1, unnecessary |
| tutorial-tls-handshake-ru-luna | 3 | 14 | 0 | 0 | 0 | LOD001 L3, unnecessary |

| Original rule | Marks | Rule + line | Evidence overlap | Action |
|---|---:|---:|---:|---:|
| LOD003 | 19 | 0 | 10 | 0 |
| RED002 (disabled by default) | 6 | 0 | 0 | 0 |
| LOD002 | 3 | 0 | 2 | 1 |
| LOD001 | 2 | 1 | 1 | 1 |
| RED001 | 1 | 0 | 1 | 0 |
| REF001 | 1 | 0 | 0 | 0 |
| Outside original rule mapping | 2 | — | 0 | 0 |

- English had 15 labeled marks and one outside the mapping. It yielded one exact match, nine overlaps and two actionable matches. Russian had 17 labeled marks and one outside the mapping, with zero exact matches, five overlaps and zero actionable matches.
- Overall, rule and primary start line matched on 1/32 labeled marks or 1/26 enabled marks. Actionable matches were 2/32 or 2/26. The two unmapped reader needs also went unanswered at their source locations. One concerns choosing a leading index column when both appear in a filter. The other concerns the visibility of the domain in the TLS example.
- All 34 annotated quotes resolved on their original lines. Fourteen narrow evidence spans overlapped, with zero matches relying on the primary-line fallback. Using the entire emitted sentence interval yields 15 overlaps. The additional overlap in Russian Terra at line 31 comes from the broad sentence interval about the primary persona. The question concerns the informativeness threshold. A line match cannot resolve that difference.
- Source segmentation matters. A table heading and a linked file fragment each became standalone sentence units, while several distinct sentences in the database example retained the same Markdown line number. Code fences supplied demonstrations visible to a human, although the CLI treated the preceding introduction as an open question. No relaxed line window was used.

## Keeps and extra advice

All twelve designated keep passages survived. In English Terra's Airlint overview, explaining why a character can occupy two UTF-16 units would strengthen the protected editor-offset example. In the TLS tutorial the certificate-versus-session-key distinction survives, though four prompts around lines 50–60 request essentially the same explanation. In the rebase tutorial the diagrams remain available and the warning at line 33 asks for a reason already stated in that sentence. Per-document keep judgments and verdicts for every emitted warning are in [adjudication.json](adjudication.json), in CLI order.

QA judged 21 suggestions helpful, 281 unnecessary, 52 harmful if followed and five redundant with another finding. Among the 357 warnings outside the two actionable pairings, 19 were useful on their own merits. On this sample the lower bound for non-useful advice is 333/359 when counting only unnecessary and harmful edits. Including repeated edits gives 338/359. Zero documents were quiet. The corpus contains generated articles with intentionally sparse annotations and a high proportion of repository overviews. Neither the original marks nor this single editorial review estimates field precision.

## Reproduce offline

The live run used ordinary Brainlint at `efb0d312ed812c3d4fdbe6c6bb283eb7b1459c7b`. Each original Markdown file kept its source bytes, assigned language and original persona, including its stated goal and misconception list. The configuration used the default load ceiling 3, informativeness floor 0, no overlay and no rule override. The ten enabled rules ran. The label names in the document IDs identify their original generators. The runtime extractor used gpt-6-luna.

All 1,056 extraction requests completed. Estimated spend from returned API usage was USD 0.33165104 against the USD 1.50 cap. The first-run bundle contains the complete ordered JSON, recordings, configurations, source hashes, per-run usage and verifier. QA independently reproduced all twelve ordered diagnostic arrays offline. Verification uses the full documents and their recorded extractions. No isolated fixture result contributes to these counts.

Run from the repository root with the locked dependencies installed. The verifier compares complete diagnostic objects, including message text. Extract the frozen source and put it first on the Python import path so later wording changes on main cannot affect the replay.

```sh
D9=$(mktemp -d)
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$D9"
git archive efb0d312ed812c3d4fdbe6c6bb283eb7b1459c7b src | tar -x -C "$D9"
PYTHONPATH="$D9/src" BRAINLINT_OFFLINE=1 .venv/bin/python "$D9/verify.py" "$D9"
.venv/bin/python qa/reports/d9-evaluation/score.py
```

The QA scorer numbers marks and warnings from one and prints their pairings. The separate engineering scorer inside the bundle reports full-interval overlap and uses zero-based warning indices. The [protocol](protocol.md) was committed at `9748c5d` before launch. The bundle SHA256 is `9ce71f9ffe2b8522c3da3dd87bc64cce7f87872c7425076f2d17104790077bde`.
