# When can the writer delete a historical aside?

The clerk can file a numbered envelope without knowing how the founding ledger reached the opening ceremony. An archivist asked where the filing rule originated needs the ledger’s volume number. Both details can interrupt the same procedure, but only the first can disappear from the whole guide.

Keep passage review opt-in. The current CLI missed both disposable anecdotes and both opportunities to move a source reference. Supplying an exact quotation linking a later instruction to its premise changed none of the recommendations. This study supports retaining the open editorial defect. It provides no validated new deletion rule.

## What the writer saw

QA froze eight new English and Russian guides with eight primary and four secondary reader positions. Runtime `c1066b4` ran the normal CLI with and without passage review. For each fresh guide, ordinary diagnostics were empty. With RED002 disabled the review reported that relevance had not been evaluated. With RED002 enabled and no supplied vote, all eight runs failed on the missing first Decisions response. **Automatic eligibility on the fresh panel is unknown.** The offline recordings contain no independent relevance probabilities.

QA supplied one primary-reader RED002 vote per guide. A second fixture carried the same vote plus quoted prerequisites where available. In each arm all eight target passages thus reached the reviewer as candidates. Four yielded explicit keep advice pointing to the later instruction. The rest yielded silence. All four secondary-reader positions were silent and had no supplied vote. Both arms got 4/8 first primary actions against the frozen key, 2/4 in each language. They found 0/2 requested cuts, made 0 harmful cuts, and suggested 0/2 warranted relocations. All 12 reader copies in each arm retained the full source. The denominator for precision among suggested cuts is zero. [Independent verdict](https://github.com/kmmbvnr/brainlint/issues/319#issuecomment-7431796700)

We also physically deleted the nominated sentence in a separate copy of every guide. QA answered the task from that copy and corrected two assumptions in the frozen key.

| Guide | After deleting the nominated sentence | Writer action |
| --- | --- | --- |
| J6 / B3 | The final instruction still says to file the numbered envelope in the open cabinet or hand over the registered roll on the completed order. The velvet bag and cushion supply no condition. | Remove the anecdote. Both missed. |
| R4 / N4 | Both procedures still work. The archivist loses the only locator for Volume Nine or fund seven. | Move the locator to an accessible source note. Both missed. |
| Q9 | The porter’s initials remain visible. The only rule requiring the registrar’s approval is gone. | Retain the approval rule. |
| E9 | The master-only rule remains. The new clerk loses the only statement that П means the assistant, so cannot establish whether to release the roll. The reader who knows the convention can still refuse release. | Retain the mapping for the new clerk. |
| A7 | The final task calls the initials the porter’s. The remaining registrar-only rule is enough to refuse filing. | The keep matches the key. Deletion did not block the task. |
| T8 | Even the intact guide requires a written order from the master without saying who signed an order marked П. | Preserve the rule and explain how to identify the signer. Keep alone leaves the task incomplete. |

The observed consequence is two newly blocked primary tasks under forced deletion. The four keep recommendations all gave the generic reason that later text returns to the detail. The shipped reviewer checks shared terms, concepts and roles. Its dependency check does not compare a prerequisite’s quoted source and target with a task answer. The additional supplied links neither supplied new votes nor changed the first advice. A missing dependency in a fixture cannot establish dispensability. These are editorial readings of complete documents, without human-participant outcomes.

## Where candidates came from on older documents

We ran the opt-in review on the original lamp, clear and scale setups using their supplied sentence extractions and exact, historically recorded Decisions responses. Across 38 sentence/reader positions, the ordinary selector nominated 9. The retrospective reviewer rendered an action at 5/9 nominated positions. The following outcomes count reader positions, so the same physical passage can occur twice. [Original goals and judgments](../editorial-focus/README.md)

- The lamp analogy drew one ordinary move-to-note warning for the adopter. Passage review said keep, preserving the explanation of why to compare readings. Both readers received a note for the service bracket. This meets the adopter’s placement goal. The maintainer’s requested shorter inline explanation remains missing. The dessert drew two ordinary warnings and no retrospective cuts.
- In the scale guide both readers got ordinary move-to-note advice for the curtains and the filler. Passage review proposed deleting only the filler, for both readers. The runner removed it from both copies. The visible worked example still gives twelve minus two equals ten, the wet-crate qualification still requires drying, and the last instruction still identifies the dispatch form. The curtains remain removable. The clear guide had no nominations or recommendations.
- Among the six frozen dessert, curtain and filler cut opportunities, all six were nominated, and two received safe cuts. The scale expert’s additional desired omission of the tare definition had no ordinary nomination. Including that opportunity gives two useful cuts and five misses across these guides. There were no harmful retrospective cuts. Ordinary advice to *move* the dessert or curtains preserves the material and does not count as deletion.

Four of five recorded published excerpts also completed with historical automatic extraction and Decisions. The selector nominated 9 of 44 sentence/reader positions: Rust old 2/13, intact control 0/4, Rust new 1/10 and Django new 6/17. Four of those nine nominations produced retrospective actions, all keeps in Django at lines 29, 32, 33 and 41. The older Rust inclusive-range detour never reached review. The old Django recording failed at sentence 8 on a missing exact request. We excluded that entire run from both denominators. The runner retains the error. [Published excerpts and upstream licenses](../publication-transfer/protocol.md)

## Regression controls and disposition

The original #309 bilingual tests still pass their permission and ordinary-background assertions and still xfail both historical cuts. Removing the retired-logo sentence leaves the inspect-and-release sequence intact. Removing the former manager’s stamp collection leaves the inventory check and ledger entry intact. In the permission variants, deletion would remove the only statement of the countersignature’s effect or the second witness’s legal significance.

On eight earlier QA passages with supplied votes, the current reviewer kept all twelve reader positions covering a convention, caveat, worked example or task step. It missed all four historical cut opportunities. A writer can still roll the poster around its mailing tube after deleting the converted-bakery sentence, or enter the recipient in the first free row after deleting the stone owls. The old study reported four successful cuts on its earlier revision. Today these sentences have claim roles and the shipped cut branch requires filler. Treating every voted claim as removable would also discard permission and archival evidence in the new panel. [Earlier scored cases](../../../qa/reports/passage-edit-trial.md)

A further experiment would need independently observed evidence of what each reader can still decide from the edited guide, including the source needed by a secondary reader. Score a missing rule separately from an already incomplete original, verify when the return instruction itself gives away the answer, and count failure to nominate a useful edit separately from the reviewer's decision. The two strict expected failures remain reproducible targets for that experiment.

## Reproduce offline

From the repository root, use the project environment. The archived fresh predictions retain the original source paths in CLI errors; a new directory changes those path strings. The inputs and QA key are CC0. [Signed score and key qualifications](qa-verdict.md)

```sh
export BRAINLINT_OFFLINE=1 PYTHONPATH=src:.
study=docs/research/passage-deletion
scratch=$(mktemp -d)
mkdir "$scratch/blind"
tar xzf "$study/inputs.tar.gz" -C "$scratch/blind"
.venv/bin/python "$study/replay.py" "$scratch/blind" "$scratch/fresh"
.venv/bin/python "$study/previous.py" "$scratch/previous"
.venv/bin/python -m scripts.editorial_focus
.venv/bin/pytest -q tests/test_passage.py
```

Each successful reader run writes the visible document after applying every proposed cut. Each fresh guide also has a forced-deletion copy. The JSON contains ordinary diagnostics, the review’s reader-specific source spans and reasons, or the transport error. The archived fresh results have SHA-256 `954fd6beaf3e87e6d74190659ce31c0af7cb95e76aab32d131fd7c7407db7213`. The frozen input aggregate was `7c1b31ed51a935ff8468b5a6ec9cbd8399d924b6942c4f06a4094c624724fb15`; the key commitment was `9b83e577e594923855d6ff28df04f23535af8ad62d8e37a4a71fd83d0737c55d`.
