# Did the reader return to the old task?

QA froze four native reStructuredText passages and exact source spans before looking at #198. The two readers are a clerk cataloguing prints and a clerk registering samples. Their goals include completing the required handoff. Each passage has a note at line 8, an instruction at line 10 and a later use at line 12. The native parser supplied the text and positions. QA supplied the extraction roles, a shared task concept, and one RED002 candidate for the note instruction. This isolates the presentation decision; it does not establish how frequently the extractor will supply these signals. [Frozen cases](../samples/task-continuity/judgments.json)

## What the shipped view tells the writer

The unmodified CLI kept all four note instructions. All displayed source spans sliced to the actual text. Adding the view changed neither the ordinary diagnostics nor reader history.

| Note and next instruction | What the reader can do | Shipped return label |
|---|---|---|
| EN: keep the blue divider handy, then enter the remaining prints | Finish the register and file its divider at 12. | Correct at 10 |
| RU: keep the yellow card nearby, then register the other samples | Finish registration and attach the card at 12. | Correct at 10 |
| EN: start a transfer slip on the blue divider, then enter its destination | Prepare the slip and hand it to the receiving desk. The destination is a field in the new slip. | Invented return at 10 |
| RU: start a waybill on the yellow card, then enter the recipient’s address | Complete the required waybill and give the card to the courier. The address belongs to the new handoff task. | Invented return at 10 |

For the two new-task cases, I rewrote line 8 as an ordinary instruction outside the note and kept the words and their order. Both readers can now see that the handoff is required. Deleting that instruction would leave the destination/address step without a document to fill in. For the two genuine returns I would keep the note and its color detail. The reader can resume work and still identify what to file afterward. Four keeps avoided four deletions; two of four return labels got the task wrong. Those are separate judgments.

## Published tutorials

On the complete #193 excerpts, I ran normal JSON and the opt-in JSON/text views with the committed production extraction and Decisions recordings. Old Django produced no passage edit. Three selected sentences at 36, 45 and 46 fell inside the compression opportunity. The shipped view chose the remedy instruction at 29 as its earlier task. Old Rust produced no passage edit and had no upstream candidate for the inclusive-range aside at 16–26. New Django produced four keep recommendations. New Rust and the separate Rust control produced none. Fresh model calls: zero.

I tried a shorter Django introduction on a copy. The index lists polls; detail and results each show a single poll. ListView and DetailView can handle the repeated fetch-and-render work. This preserved the tested voting baseline at 16–18, the lost-vote caveat, numeric example and remedy link at 20–31, and all three conversion steps beginning at 52. It also narrowed the sweeping Python-code claim. Deleting the entire selected stretch would lose the mapping that makes the conversion intelligible. A writer can read this result as one useful compression on this particular excerpt. No human reader was observed.

## Reproduce

From the repository root, for the English handoff example:

```sh
d=qa/samples/task-continuity
BRAINLINT_OFFLINE=1 brainlint check "$d/en-new.rst" --lang en --config "$d/en.yaml" --backend replay --fixtures "$d/en-new.json" --passage-review
```

Use each matching document/fixture pair and its language profile. The production recordings can be replayed with `BRAINLINT_OFFLINE=1 python -m scripts.publication_transfer`. Add `--audit` to inspect the selected and displayed anchors.
