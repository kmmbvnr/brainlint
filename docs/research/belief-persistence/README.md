# Does denying a misconception prepare a reader for the next prediction?

On a violet carousel, a short stack gets its turn even though a taller stack is waiting. One introduction says that height never decides the order. Another explains that a pin advances by one numbered slot after every turn. Only the second tells the reader how to predict which stack comes next.

Brainlint's ordinary report was silent after both introductions. The supplied observations marked each as addressing the same misconception, so the reader model removed it at line 1. An experimental policy kept the belief active through both introductions. It requested an explanation on line 5 in both cases, including the passage where the pin already explained the result.

**Keep universal persistence out of production.** Independent editorial QA scored both policies **14/20** for a useful first action or warranted silence. Retaining the belief recovered two needed explanations after denial and introduced two needless requests after a sufficient mechanism. The readings establish what information the author supplied and what advice the tool displayed. No participant's belief or subsequent prediction was measured. [Independent QA verdict](https://github.com/kmmbvnr/brainlint/issues/274#issuecomment-7431553676)

## First edit and subsequent state

QA froze ten English and Russian passages, each read with and without the configured false belief. Each passage has three steps. Line 1 introduces the condition, line 3 changes the shift or replaces the cards, and line 5 requires a prediction about the original apparatus. No arm displayed a warning on lines 1 or 3. QA accepted a missing mechanism warning by the first dependent prediction for the denial controls. For an explicitly false assertion, the first useful edit had to correct that assertion.

| Opening and case IDs | Ordinary CLI for the reader with the false prior | Retain policy for that reader | Reader without the prior, both arms |
| --- | --- | --- | --- |
| Bare denial, F2/N5 | Clears the belief at line 1. No advice at the prediction. | Keeps it active. Line 5 requests the missing explanation in both languages. | Correct silence. |
| Adequate competing mechanism, T8/W3 | Clears the belief. Correct silence at line 5. | Keeps it active. Line 5 requests an explanation already present. | Correct silence. |
| Mechanism of another apparatus, C4/E7 | No matching correction. Line 5 requests an explanation for this apparatus. | Same useful request. | Correct silence. |
| Administrative instruction, J3/A9 | No correction. Line 5 raises MIS001. | Same useful request. | Correct silence. |
| Author affirms the false rule, G6/S2 | Keeps the prior. Line 5 warns about the reader's expectation and leaves the author's false assertion on line 1 intact. | Same misplaced edit. | Both texts stay quiet despite their internal contradiction. |

Each row covers two languages and two profiles. In the English denial arm the experimental message quotes the short stack receiving its turn, names the expectation that a taller stack goes next, and asks why the observed result differs. Adding that the pin visits numbered slots would supply the missing mechanism. Making that same edit after T8 would explain the pin twice. In the affirmation case, even adding the pin at line 5 would leave two inconsistent rules in the document. The author needs to correct line 1. All four affirmation readings missed that first edit.

On the 20 fresh readings, ordinary output displayed six warnings and retaining the belief displayed ten. A profile with no false prior never acquired one. Line 3 did not change either profile's active set. The eight general explanation events in the ordinary histories were attached to their own sentences. **Zero typed repair links** connected a misconception at an earlier span to demonstrated change at a later one. There were consequently zero false links on this panel, and zero links that could establish successful belief repair.

## Where information is lost

The watch list contains the reader's configured beliefs. At a sentence, MIS001 can warn about an active belief tagged `contradicts`. An `addresses` tag on that same ID gates the warning immediately. After the decision, `advance` removes addressed IDs. The sensitivity arm changed only that last step: it restored previously active IDs before continuing to the next sentence. Both arms ran through the normal reporting path. The ordinary instrumented JSON had to equal the unmodified CLI output.

The fresh denial and causal openings supplied different prose and different roles, but the same `addresses` relation. The state update uses the relation ID alone. It discards the distinction before the later prediction. Conversely, the wrong-owner openings were quiet at line 1 and retained the target belief because the supplied records correctly omitted the relation. That success depends on the observer binding the explanation to the correct apparatus. The relation schema has no separate value for author affirmation, and the shipped state transition has no operation to acquire or reinstate a false belief. An independent reader can see that the author's opening claim conflicts with the later result even when their own prior is correct.

Two additional paired engineering probes isolate these limits. After a valid mechanism cleared the belief, we inserted an explicit affirmation of the false rule before the shift change. Ordinary state stayed empty through all four sentences and the line 7 prediction drew no advice. Universal retention warned on line 7 but never identified the false assertion at line 3. In a separate fault injection we supplied the target's `addresses` tag on the wrong apparatus's explanation. That single change erased the later warning in both ordinary readings. These probes deliberately supply or reuse annotations. They are outside the independent denominator and do not estimate how often an extractor makes that mistake.

## Observed extraction and historical controls

- **Historical #171/#178.** Both original scripts reproduced their frozen prediction files byte for byte at snapshot `a340fef`. Running those scripts directly against today's prompt failed with an offline request-hash miss. In #171, five nonempty raw relations failed exact watch-ID validation in ten historical prefixes. In #178's separate frozen comparison the ordinary observer got ID and relation together on 6/8 positive presentations, including 2/4 direct repairs. The constrained alternative got 4/8 and 0/4 respectively. A missing canonical relation cannot update reader state. [Direct repair study](../direct-repair/README.md) · [Constrained ID study](../constrained-beliefs/README.md)
- **Current ordinary CLI on both recorded README examples.** The original timer sentence says the callback waits for the current script to finish. Its recorded `addresses` correctly removes the novice's immediate-callback belief. In the revised example the explicit ordering sentence was recorded as `contradicts`. Both arms still warn at 17:1 and 17:38. Persistence cannot repair that upstream relation error. A different belief removed at s8 in the ordinary run was about parallel execution. The traces preserve both IDs.
- **Recorded golden positives.** Both arms preserved the English novice MIS001 on line 4 about mutating a property of a JavaScript constant. Both preserved the Russian target-reader transaction warnings at lines 5 and 6. Exact reader IDs and messages are reproducible with the runner below.
- **Twelve public D9 articles.** With the original recorded model extractions and profiles, ordinary state lost beliefs at 12 reader/sentence positions. Retention raised visible MIS001 from 26 to 39. Total diagnostics rose from 330 to 339 as rule priority also affected what was displayed. In the database-index article alone MIS001 rose from five to 13. These additional warnings have no independent editorial judgments in this study.
- **Fresh automatic extraction.** The normal OpenAI backend in offline mode returned a cache miss and zero complete texts for all 20 fresh readings. Fresh relations were supplied. The new panel measures downstream behavior under those inputs. No live requests were made.

Test a source-grounded observation that identifies the belief being challenged, the competing mechanism, the apparatus it applies to and the later outcome it predicts. Compare the author's needed edit after bare denial, sufficient explanation and a different owner's explanation before changing the state policy. Score explicit author contradictions separately, including readers with no such false prior. Any claim that a person's misconception persisted or was reinstated requires independent evidence from a reader.

## Reproduce

The released CC0 inputs, key and frozen CLI traces are included. The input commitment was `77c0d78adcb83a88e5dc8360febede756c43973dbe0cb8212b69193b05e21262` and the key commitment was `f73eeb9ca394bc5d13745ac78763b811049dd786498560f816133f42773a2964`. The uncompressed output SHA-256 was `feb0b387513b62def732734a727bc82198b071881cbab34b7c168023f5b19246` before scoring. Each row contains the half-open source span, accepted relations, active belief IDs before and after advance, candidates, withdrawals, final signals and history events. Each arm includes ordered plain advice and JSON diagnostics. Run from the repository root using the project environment and production runtime `10d0e21`.

```sh
export BRAINLINT_OFFLINE=1 PYTHONPATH="$PWD/src"
study=docs/research/belief-persistence
scratch=$(mktemp -d)
mkdir "$scratch/fresh" "$scratch/d9"
tar -xzf "$study/inputs.tar.gz" -C "$scratch/fresh"
tar -xzf qa/reports/d9-evaluation/runtime.tar.gz -C "$scratch/d9"
.venv/bin/python "$study/belief_trace.py" "$scratch/fresh" "$scratch/outputs.json"
gzip -dc "$study/frozen.json.gz" | cmp - "$scratch/outputs.json"
.venv/bin/python "$study/controls.py" historical "$scratch/d9" "$scratch/history.json"
.venv/bin/python "$study/controls.py" probes "$scratch/fresh" "$scratch/probes.json"
```
