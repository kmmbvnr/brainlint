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

For the two new-task cases, I rewrote line 8 as an ordinary instruction outside the note and kept the words and their order. Both readers can now see that the handoff is required. Deleting that instruction would leave the destination/address step without a document to fill in. For the two genuine returns I would keep the note and its color detail. The reader can resume work and still identify what to file afterward. The view recommended zero cuts. Two of four return labels got the task wrong. In the Russian resumption it cited line 10 as later use, although the yellow card is attached at 12.

## Published tutorials

On the complete #193 excerpts, I ran normal JSON and the opt-in JSON/text views with the committed production extraction and Decisions recordings. Old Django produced no passage edit. Three selected sentences at 36, 45 and 46 fell inside the compression opportunity. The shipped view chose the remedy instruction at 29 as its earlier task. Old Rust produced no passage edit and had no upstream candidate for the inclusive-range aside at 16–26. New Django produced four keep recommendations. New Rust and the separate Rust control produced none. Fresh model calls: zero.

I tried a shorter Django introduction on a copy. The index lists polls; detail and results each show a single poll. ListView and DetailView can handle the repeated fetch-and-render work. This preserved the tested voting baseline at 16–18, the lost-vote caveat, numeric example and remedy link at 20–31, and all three conversion steps beginning at 52. It also narrowed the sweeping Python-code claim. Deleting the entire selected stretch would lose the mapping that makes the conversion intelligible. A writer can read this result as one useful compression on this particular excerpt. No human reader was observed.

## Study and integrated verdict

Functional pass for the study at `9dc048b` and integrated `8b88c22`. The full study replay produced byte-identical output on both commits. Production gained no new recommendation. Default and opt-in JSON matched after removing the two presentation fields across nine CLI inputs.

Editorial verdict: keep this a study. On the five published excerpts the alternative added one useful compression, on old Django alone. Line 52 starts conversion after testing the vote; calling it a literal return to voting would misdescribe the tutorial. The alternative made zero proposals on the four independent native passages: no new invented returns, but neither genuine resumption identified. The two existing false returns remain visible.

On the supplied replacement-paperwork controls the alternative abstained on both explicit dependencies. It recommended shortening line 9 on both indirect variants, where line 13 files the new document's number. I shortened the English statement to “A signature authorizes changes.” That drops which record can change. Russian “Подпись разрешает правку.” also drops whose signature counts. Keeping the example gives one instance of supervisor sign-off, without stating the general permission accurately. A careful writer could preserve the rule in a shorter sentence, but the advice gives no reason to target it. That makes two unsafe targets out of three new recommendations overall. The shipped Russian view separately suggests deleting the sentence entirely in both versions; removing it leaves only the example. Tracked in #202.

The supplied #172 controls retained the harmless English and Russian cuts for both readers (4/4), and kept the route, crescent, caveat, example and clear controls for both readers (14/14). These are controlled decisions, not fresh extraction estimates.

## Reproduce

From the repository root, for the English handoff example:

```sh
d=qa/samples/task-continuity
BRAINLINT_OFFLINE=1 brainlint check "$d/en-new.rst" --lang en --config "$d/en.yaml" --backend replay --fixtures "$d/en-new.json" --passage-review
```

Use each matching document/fixture pair and its language profile. The production recordings can be replayed with `BRAINLINT_OFFLINE=1 python -m scripts.publication_transfer`. Add `--audit` to inspect the selected and displayed anchors.

Run the study with `BRAINLINT_OFFLINE=1 PYTHONPATH=. python docs/research/passage-continuity/replay.py`. To test its alternative on the four independent native fixtures, run `BRAINLINT_OFFLINE=1 PYTHONPATH=. python qa/samples/task-continuity/replay_study.py`. Each prints zero proposals in the latter check.
