# What changed for a writer reading Feynman with brainlint?

**The latest changes produced identical output on all three inputs.** I compared pre-study main `ace7371` with integrated main `2329b7d` after #203. Ordinary text, JSON, summary, explain, expanded summary and the default-config passage view matched byte for byte (18/18 comparisons). Earlier fixes did help: the writer can leave the energy introduction alone, and the tool now distinguishes an observed temperature rise from a definition of heat.

| Input and location | Earliest reproduced result | Current result and editorial judgment |
|---|---|---|
| §4-1, 3:142 | LOD002 asked for a gloss of theoretical physics. | **Better.** Zero findings. Adding the requested gloss to a copy repeated the introductory purpose without helping the reader identify what stays constant. |
| §4-1, line 5 | The short summary reproduced three whole sentences as learning bullets. | **Better.** The takeaway describes a conserved numerical quantity. The three visible learning bullets now name concepts. Expanded evidence still quotes the same sentence under several concepts. No open question or essential missing bridge in this excerpt. |
| §4-4 intact, 7:1 and line 9 | The observation closed the evidence question. | **Unchanged and correct.** Zero open questions. The compact takeaway gives the definition at 11. Expanded evidence at 9 identifies the warmer spring or lever and links the temperature reading to residual kinetic energy. |
| §4-4 with the observation deleted, 7:1 | Silent miss. The following definition falsely closed the question. | **Better.** Exactly one open question, asking how the reader knows kinetic energy remains. QUD002 locates it at 7:1. The first divergence is sentence five, now the definition at 9:1. Restoring the original observation produces the byte-identical intact control and clears QUD002. |
| Both §4-4 versions, 1:1 and 5:1 | REF001 on the opening reference and RED001 on the exclamation. | **Unchanged.** Naming the energy of visible motion on a copy makes the excerpt easier to enter in isolation. Its original antecedent lies outside the chosen boundary, so this does not justify editing the lecture. Removing the exclamation preserved the physics but weakened the pause before the evidence question. I would keep it. |
| Broken §4-4, 9:1 | LOD002 asked for a general premise about forms of energy. | **Unchanged distraction.** Adding that premise on a copy leaves the reader without an observable test. Expanded evidence also suggests a kinetic-energy definition. Neither supplies the missing measurement. Restore the observation instead. |

The full current ordinary-warning counts are 0, 2 and 4. Of the four on the broken excerpt, only QUD002 addresses the deliberate deletion. No measured regression and no remaining silent miss of that deletion. The compact intact summary still makes the writer expand it to see the evidence. These are simulated novice judgments on two short excerpts from one chapter, with one controlled deletion. They do not measure human satisfaction or the rest of the lectures.

## Inputs and reproduction

Local originals from #87 and #99, including the separately recorded broken input, matched the original boundaries. §4-1 has its heading and first two paragraphs, seven sentences. §4-4 starts after the preceding account of visible motion and ends at the definition of heat. It has six sentences intact and five after removing only the thermometer observation. The built-in English primary target reader had no configured domain vocabulary. All three actual extractions used gpt-6-luna, extract-v2, reasoning effort none. [Caltech chapter 4](https://www.feynmanlectures.caltech.edu/I_04.html) · [Original energy evaluation](public-passages.md) · [Original evidence-question comparison](../../docs/research/observation-answer.md)

| Local input and recording | Input SHA-256 | Recording SHA-256 | Historical cache hits / misses (calls) |
|---|---|---|---|
| energy.md / energy-record.json | f52fca8c9a50a5195985ab4154d62dfa63c8a6d3a5812ec1d3e260d6fc3897a3 | 3ed4c07bec0759b4fd787f47dc21d80dacf5017987e4fcbcd964f83c0c7e6eca | 0 / 7 |
| original.txt / live-original.json | c538e0776775b3bfa26ac2e866298c7180efae855e4e04e4a5cbac3d17921a90 | f9d85f94f0636396cc7dfc975b2667ff5d03562caf1d429aeb591d31c44d7c69 | 0 / 6 |
| removed-answer.txt / live-removed.json | 3d7ac092f6400254879f1e444f4ce2bda3c6e7e3d792b98451b4073ed152dfb5 | 8c27d33303a843b23f5396c99ed3cd23680d8605df8e5274e73b95f2226990a7 | 4 / 1 |

Replayed the same fixture bytes against `6f04b4a` (original energy check), `25612e5` (first energy summary), `0081294` (original spring comparison), `0977a1e` (corrected warning baseline), `ace7371` and `2329b7d`. The earliest CLI lacked the summary option. Each completed replay used all 7/6/5 recorded extraction rows, zero missing rows, zero network calls and no response-cache lookups. No new extraction or cost.

```sh
BRAINLINT_OFFLINE=1 PYTHONPATH="$revision/src" python -m brainlint check "$input" --backend replay --fixtures "$recording"
BRAINLINT_OFFLINE=1 PYTHONPATH="$revision/src" python -m brainlint check "$input" --backend replay --fixtures "$recording" --reader-summary --explain
```

On integrated main, adding `--passage-review` with the original profile gives status `disabled` for all three inputs. With only RED002 enabled in a separate profile, all three stop at the first missing recorded RED002 decision for the target reader. Thus optional passage-edit quality is unevaluated here. The ordinary RED001 instruction to cut the exclamation was evaluated above.
