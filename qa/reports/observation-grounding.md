# Which item had the purple tab?

**Functional verdict.** Revised #177 head 19b5f4e and integrated 2b74ffb pass the original short observation and the independent wrong-owner controls. At first head 0777ebf the same evidence could incorrectly ground an action on the wrong item. On the revised head, the production late-rule recording preserves the original gap but supplies no repair event.

**Editorial verdict.** A new volunteer reading the short sorting article now gets LOD002 at the first unsupported instruction, line 9:1. It names the missing rule connecting a green stripe to the lower tray. I followed the advice by writing “At this desk, envelopes with a green stripe go in the lower tray.” before the instruction. The volunteer can now choose the tray, even for a white envelope. The preserved address instruction still tells them how to place it. This is an independent QA judgment about usability.

## What the seven original recordings show

On the actual extract-v3 recordings from #149, the short observation, explicit observation and declarative conclusion all located the first gap at 9:1 and explained the missing sorting rule. The late version also located the gap at 9:1. Its history has no repair at 11. That sentence describes green *envelopes*, and its extraction uses the stripe concept without introducing a rule. The intact version was silent. The first attempted edit produced one warning about the potential distinction between the stripe color and the envelope color. The precise edit was silent. Across the four expected line-9 sorting gaps, four correct locations and four usable explanations. Zero false wrong-owner claims in these seven single-object texts. Of one intended later repair in the production corpus, zero were linked.

## Independent transfer

Before inspecting the implementation, I froze a folder/score procedure for a new clerk. The clerk knows colors but has never seen this filing rule. Seeing a purple tab on a folder does not establish its destination. Seeing it on the folder cannot establish that the *score* has a purple tab. The independent tests below use supplied extraction evidence. [Frozen reading](https://github.com/kmmbvnr/brainlint/issues/176#issuecomment-7416398441)

| Procedure | Revised output and reader decision |
|---|---|
| Clear short reference / exact reference | Both warn at 7:1 and name “Folders with purple tabs belong in drawer four.” The clerk can repair the instruction by writing the convention first. |
| Rule already stated | No warning. The instruction is executable. |
| Rule stated afterward | Gap at 7, linked repair at 9. The later statement helps from that point onward. |
| Purple folder tab, white score tab | No false claim that the score has a purple tab. A writer still needs to justify filing the score. Silence is an abstention on the supplied false premise. |
| Invented striped property | No false claim that the clerk saw stripes. |
| Two attachments in one instruction | “Ignore the tab on the folder and inspect the tab on the score.” produced an unsafe folder-based warning on 0777ebf. The revision abstains. It also abstains in reverse order, even though the writer now intends the folder. This is one conservative missed link. |
| PM envelope regression | “Ignore the stripe on the envelope and inspect the stripe on the folder.” no longer grounds a rule about the envelope. “Inspect the stripe on the envelope.” still warns at 9:1. |

The revised folder fixtures gave 3/3 correct gap locations on the clear short, explicit and late variants, 1/1 explicit linked repair, and 0/3 spurious diagnoses for wrong owner, invented property and diverted attention. The reverse-order missed link is outside those three clear positives.

I repeated all seven original recordings and ten independent/PM controls on the integrated revision. Locations, messages and repair verdicts agreed with the reviewed head. All runs used BRAINLINT_OFFLINE=1. To reproduce the actual article, run:

```sh
d=qa/samples/returns-desk
brainlint check "$d/missing.md" --backend replay --fixtures "$d/missing.json"
brainlint check "$d/late.md" --backend replay --fixtures "$d/late.json" --reader-summary --explain
```

For the independent controls, extract `.cases.short.text` and `.cases.short.fixture` from qa/samples/folder-observations/cases.json into a Markdown and JSON file, and use the same commands. The other keys reproduce the paired controls.
