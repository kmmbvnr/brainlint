# Does the reader need the definition before acting?

A writer tells a beginner to file a signed slip in the *velin*. The next sentence identifies the velin as the inside pocket with a stitched rim. Moving that sentence before the instruction makes the task executable. In another passage the writer asks the beginner to guess which pocket has that name before checking the legend. Moving the same definition spoils the exercise.

**Keep the proposed timing rule out of production.** In independent English and Russian controls it recovered the two immediate filing instructions and interrupted both guessing exercises. Complete first advice or warranted silence stayed at 20/24. The first sentence in each pair produced the same decision inputs used by the proposal, including an instruction event, a grounded use of the unknown label, no recorded prerequisite, and a matching definition one sentence later. The different purposes were expressed in the prose. The tested fields did not capture whether the reader needed the identity to complete that step. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/325#issuecomment-7431397824)

## What was tested

Production runtime `3fd5f94` normally withdraws LOD003 when a matching term introduction arrives within its late-resolution window. We captured the ordered ordinary CLI diagnostics for every case and froze one additional proposed edit before scoring. To qualify, the reader had to have an isolated LOD003 candidate for one named, source-grounded term, an instruction event using that term, and a forward withdrawal to its definition. The proposed edit identified both the original action line and the later definition line. The comparator excluded competing candidates and backward duplicate suppression. Every instrumented run had to reproduce the ordinary CLI JSON. [Frozen comparison rule](https://github.com/kmmbvnr/brainlint/issues/325#issuecomment-7431380715)

**Original cases.** On #281 E4/S8 the supplied role was instruction. The proposed edit moved the definition from line 3 before the action at line 1 for both beginners. On G2/H3 the supplied role for the guessing prompt was claim, and the proposal preserved both reveals. All four knowledgeable-reader reports stayed quiet. The ordinary CLI was silent on all eight readings. The separate #282 prefix probe found that two model readers could not choose the correct card until they learned the local mapping. That demonstrates the need for information to perform that task, but it does not tell us when a writer expects an instruction to be carried out. [Trace study](../first-difficulty/README.md) · [Prefix study](https://github.com/kmmbvnr/brainlint/issues/282)

**New cases.** QA froze 12 unfamiliar English and Russian passages with learner and trained profiles. The key was held until the ordered ordinary CLI output and all proposed additions were frozen. To score the proposed first edit, QA combined each addition with the ordinary findings in source order. That arm is a reconstruction of a possible report. Only the ordinary arm ran as shipped.

| Editorial outcome | Ordinary CLI | With proposed edits |
| --- | ---: | ---: |
| Useful first edit when an edit was required | 2/6 | 4/6 |
| Useful edit somewhere in the list when required | 2/6 | 6/6 |
| Warranted silence | 18/18 | 16/18 |
| Complete first edit or warranted silence | 20/24 | 20/24 |

| Paired cases | What happened for the learner |
| --- | --- |
| L8/P5, immediate filing | Ordinary silence. Both additions correctly moved the identifying detail from line 3 to before line 1. |
| Q3/E2, guessing before checking | Ordinary silence preserved the exercise. Both additions disclosed the answer before the reader could guess. The observation classified guessing as an instruction in both languages. |
| A6/Y9, preview | Both arms allowed the diagram to preview a term defined on the following line. |
| R2/G6, definition first | The reader reached the filing step with the definition already available. Both arms were silent. |
| V4/N8, unrelated later definition | Both arms retained the original request to identify the filing location. Neither linked it to the definition of the other term. |
| J7/B4, preview followed by a separate task | A harmless preview on line 1, an unrelated instruction on line 3, the actual filing action on line 5, then the definition on line 7. The added edit linked lines 5 and 7 correctly. The earlier ordinary warning still told the author to define the term at the preview, so the first action remained wrong. |

All 12 trained-reader reports stayed quiet. The sequential controls matter because an editor following only the first suggestion would still change the harmless preview. Extending the window until it reaches a definition would not establish when the reader first needs the concept.

## What ordinary extraction establishes

The new cases and original #281 cases used supplied observations. We also checked the normal OpenAI backend with offline mode enabled and the key unset. The local cache produced **zero complete texts in 32 readings** (eight original and 24 fresh), checked using automatic version selection and the supported v2, v3 and v4 overrides. A missing cache entry is an unavailable measurement. It cannot count as warranted silence.

Separately, we replayed actual existing model extractions for all 12 D9 documents and 30 golden cases using their original text and profiles. None contained a forward LOD003 withdrawal, the event this proposal requires. Those 42 documents provide zero applicable timing comparisons. No estimate of normal extraction accuracy on the new timing pairs follows from them.

The result supports a bounded next experiment: at the prefix, identify the operation the reader must complete, what observable outcome would count as completing it, and whether knowing the label is necessary at that point. Require the source evidence for each part and allow an unavailable answer. Test that observation independently on action, guessing and preview-then-action pairs before connecting it to author advice. The present study gives no basis to change withdrawal defaults or secondary-signal ranking.

## Replay

The archive and key are QA's released CC0 materials. The first config freeze lacked a primary audience. QA added that declaration before scoring. The corrected input commitment is `3e477e53df993bb3177cd1bb218aa0d6ba3bd024e067b809c316a6231f903618` and the key commitment is `fb3baa6ed9f6ae3d9c72911f5fb214c7a4bf0c6747a91f5f8336da64a2b8157e`. The SHA-256 of the uncompressed frozen predictions is `46f2987394d2ddd361ce1624378c366d7655b39476b760278e60022eb02e70ea`. The complete ordinary prefix/event trace delivered separately to QA had SHA-256 `1a6a5acfe4ee51ffa215a07ad9cd05d519c8476da20a7c1f66440251fcd73406`. Predictions contain ordinary messages, source spans, reader identity and both ends of each potential move.

Run from the repository root using the project environment and runtime at `3fd5f94`. The original #281 inputs and event-trace runner are published in PR #327.

```sh
export PYTHONPATH="$PWD/src" BRAINLINT_OFFLINE=1
study=docs/research/definition-timing
scratch=$(mktemp -d)
mkdir "$scratch/transfer" "$scratch/d9" "$scratch/original"
tar -xzf "$study/transfer.tar.gz" -C "$scratch/transfer"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/d9"
git show 4f3bbd7:docs/research/first-difficulty/inputs.tar.gz | tar -xz -C "$scratch/original"
git show 4f3bbd7:docs/research/first-difficulty/replay.py > "$scratch/trace.py"
.venv/bin/python "$study/compare.py" "$scratch/transfer" "$scratch/transfer.json"
gzip -dc "$study/predictions.json.gz" | cmp - "$scratch/transfer.json"
.venv/bin/python "$scratch/trace.py" "$scratch/transfer" "$scratch/prefix.json" --events
.venv/bin/python "$study/compare.py" "$scratch/original" "$scratch/original.json"
.venv/bin/python "$study/recordings.py" "$scratch/d9" "$scratch/recorded.json"
```
