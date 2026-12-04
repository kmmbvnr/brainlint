# When a demonstrative refers to an event

“This prints \"now\" first” points to the execution of the two code statements immediately above it. In «Это называется коллизией», the writer names the event just described: two keys landed in one bucket. Treating either demonstrative as a technical term makes the advice worse. A current-sentence span check would catch the invented Russian use of «корзину», but both demonstratives themselves are present. Recovering the referent also requires checking what the preceding passage describes. [English passage](../../examples/en/event-loop.md) · [Russian passage](../../examples/ru/hash-table.md)

## Offline intervention

The replay reads the original extractions, ignores illustrative signals, and computes decisions for all three example personas. In a second pass it omits the annotated event from the list of concepts used as known. In EN s6 this removes the mapping from “This” to page responsiveness. In RU s7 it removes the mapping from «Это» to the hash table and the absent «корзину» use. It retains the current definition of collision, its surface «коллизией», and the recorded claim. This manual intervention tests the effect of correct resolution. It does not estimate how accurately an extractor can perform that resolution. [English recording](../../examples/en/fixtures/event-loop.json) · [Russian recording](../../examples/ru/fixtures/hash-table.json) · [Probe](replay_event_references.py)

| Passage | Recorded winner → corrected winner, novice / target / expert | What changed |
|---|---|---|
| EN s6, pinned e05b8d6 and integrated ae641d7 | MIS001 → MIS001 / LOD003 → LOD002 / LOD003 → LOD002 | Load 1/1/1 → 0/0/0. LOD003 also disappears from novice's lower-priority candidates. The timer prerequisite still generates LOD002. Reference repair alone does not settle whether that prerequisite or the misconception finding is justified. |
| RU s7, e05b8d6 | LOD003 → OK / LOD003 → OK / OK → OK | Load 3/3/0 → 1/1/0. Novice and target still encounter the named collision definition. |
| RU s7, ae641d7 | LOD001 → OK / OK → OK / OK → OK | The source and recording are identical. The integrated decision pipeline already changed the winning rule. The underlying spurious load survives until the reference correction. |
| EN s9, explicitly named control, both revisions | LOD003 → LOD003 / MIS001 → MIS001 / OK → OK | “Promise callbacks” remains a named use of promise. Load remains 3/2/0. The novice still gets the undefined-term warning. |

Check downstream reader state as well as the corrected sentence. On integrated main, RU s8 changes from OK to LOD003 for target after the repair: removing the false uses also removes their contribution to reader state. The recorded analogy maps the coat hook to a bucket. This is a separate interpretation that needs review. On the pinned revision RU s8 already emitted LOD003 for target. The RU s10 results within each revision and the EN s7 results were unchanged.

## Proposal for PM triage

Keep two pieces of evidence for each reference. First, record the literal mention in the current sentence with local offsets. Second, identify its antecedent as a concept, a preceding proposition, an intervening code block, or unresolved. Give a prose antecedent a sentence ID and a code antecedent its block location. On these cases EN s6 points to the preceding timer block, RU s7 to the proposition in RU s6, and EN s9 keeps its ordinary concept ID. «корзину» can locate evidence in s6 only. Validate each span against the text of the location it claims.

A resolved event can support the sentence's claim without adding a new vocabulary item to load or refreshing a named concept. When several referents remain plausible, preserve uncertainty for review. A blanket exemption for “this” or «это» would also suppress genuine unresolved references. Before a schema change, annotate a held-out mix of resolved events, genuine dangling references and named concepts in both languages. Measure antecedent type and location separately from the resulting author advice. This proposal has two positive examples and one named control, selected because their diagnoses were known.

Run with the project's Python dependencies installed. The article files, configs and extracted fixtures match at both tested revisions. To run the historical decision layer, extract `src` from e05b8d6 into a temporary directory and put its `src` first on PYTHONPATH.

```sh
BRAINLINT_OFFLINE=1 PYTHONPATH=src python docs/research/replay_event_references.py
```
