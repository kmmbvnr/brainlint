# When does an example resolve overload?

Copying “key” and “port” into notes exercises the spelling of both words. It gives a reader no way to use either concept. In contrast, a key identifying order 42 and port 443 accepting its connection give each concept a concrete job. At revision `27a4415`, brainlint withdraws the opening LOD001 in both cases. The text differs, but the synthetic extraction supplies the same example role and the same two used IDs. No function of those fields alone can distinguish them. [Issue and executable reproducer](https://github.com/kmmbvnr/brainlint/issues/49) · [Current withdrawal logic](../../src/brainlint/rules/postpass.py)

## Offline results

The first three rows use the same definition and student profile with a load ceiling of one. The final two replay the actual en-07 model recording with the golden novice profile. “Retain” means the LOD001 candidate survives priority selection, including as a secondary signal. No model calls were made.

| Follow-up after the dense definition | Current LOD001 | Writer's expected LOD001 | Evidence for a worked explanation |
|---|---|---|---|
| Copy the key into notes | Retain | Retain | Neither the relation to a record nor a port's role is demonstrated. |
| Copy the key and port into notes | Withdraw at s2 | Retain | Both terms occur, but copying them would work identically with arbitrary words. |
| Key identifies order 42 and port 443 accepts its connection | Withdraw at s2 | Withdraw at s2 | A specific object is identified and a specific service endpoint accepts a connection. |
| en-07 stops after creating the counter | Retain below MIS001 | Retain | Returning the inner function sets up access to the outer variable. The effect after return is still unobserved. |
| en-07 includes the three calls after return | Withdraw citing s2 and s3 | Withdraw citing s2 and s3 | The returned function uses the same captured count. Results 1, 2 and 3 after the creator has returned demonstrate persistence. MIS001 remains a separate candidate. |

The existing test agrees on four of five selected variants. Counting agreement here describes the reproducer only. In particular, scoring only the visible top warning on en-07 would hide the withdrawal under MIS001. [Closure passage and expected reader judgments](../../tests/golden/en-07-example-after-dense.yaml) · [Recorded claims](../../tests/fixtures/golden/en-07-example-after-dense.json) · [Offline closure replay procedure](../../qa/reports/postpass-author-evaluation.md)

## Proposal for PM triage

For each dense concept, require evidence that a concrete participant, operation or outcome illustrates the role assigned to it in the opening. Keep the evidence sentence ID and a source span. One word appearing again contributes no such evidence. The concept itself need not be repeated verbatim: after return, the successive counter values explain variable lifetime. Accumulate evidence only across the configured example window, then withdraw if the evidence covers every dense concept. Preserve all contributing sentence IDs.

As a manual check, assigning evidence by that criterion gives no covered IDs in either copy instruction, key and port in the worked network sentence, and coverage of the full closure definition only after s3. These are hand judgments using the stated expectations. They do not establish an automatic classifier's accuracy.

The current extraction can return atomic claims. In en-07 they describe initializing count, returning increment, and the observed sequence after return. A claim can also merely direct a reader to copy words. Requiring any nonempty claim would miss that distinction. Before changing extraction, compare blind annotations linking each dense concept to an explanatory claim or span on new passages in both languages. Include complete worked examples, partial examples, analogies and examples that repeat every term. Report false withdrawals separately from missed withdrawals. If extraction supplies no verifiable relation, retain the candidate pending stronger evidence.
