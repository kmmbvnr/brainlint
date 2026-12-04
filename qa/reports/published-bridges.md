# Does the author need to move the explanation?

## Judgments frozen before extraction

**Astronomy.** A novice wants to explain why the same lunar face stays visible and reproduce it with a partner. In the intact paragraph the physical premise at line 3 supports the consequence at 4. Leave the simulation and the invitation to face a partner in place. After deletion the first unsupported consequence is at 3. The exercise gives an analogy at 6, but does not explicitly establish the Moon's two equal periods. In the delayed variant the same consequence at 3 is repaired at 4. Move the premise back one sentence. No new definition or question is necessary.

**Git.** A first-time contributor wants to predict whether a second edit will enter their commit. The first status transcript and surprise at 25–27 invite an answer. In the intact passage 28–29 explain the snapshot and its consequence before the instruction at 30. Deleting both sentences removes the explanation while preserving the recipe. The first instruction that now needs the premise is 28. The reader can copy it but cannot predict which version a commit would take. In the delayed version the same two sentences repair the explanation at 42–43 after the commands. Move them before 28. Keep the status transcript, the surprised reaction and the concrete command. The local aim to include an additional edit makes the repeat-add instruction a natural purpose control for #168.

Selections and alterations are for noncommercial QA. English: OpenStax, Fraknoi, Morrison and Wolff, *Astronomy 2e*, §4.5, “The Moon’s Revolution and Rotation,” paragraph fs-id1168047388092. Kept its section heading, flattened inline emphasis, omitted the figure and its cross-reference, and put one sentence per line. Russian: Chacon and Straub, *Pro Git*, second edition, Russian translation, “Запись изменений в репозиторий,” source lines 142–185. Kept both terminal blocks, converting AsciiDoc fences to Markdown. The delayed variant moves only the identified bridge. [English source](https://github.com/openstax/osbooks-astronomy/blob/dff6acf8df597ceda73985308f838ed38417a606/modules/m59788/index.cnxml) · [English license](https://github.com/openstax/osbooks-astronomy/blob/dff6acf8df597ceda73985308f838ed38417a606/LICENSE) · [Russian source](https://github.com/progit/progit2-ru/blob/6dd7ab684be635046f4a04aef5cdd87c0da32fac/book/02-git-basics/sections/recording-changes.asc#L142-L185) · [Russian license](https://github.com/progit/progit2-ru/blob/6dd7ab684be635046f4a04aef5cdd87c0da32fac/LICENSE.asc)

## What the author should change

Keep both intact explanations. Restore the missing premise in each deletion. In both delayed versions move the existing premise back before the dependent sentence. These four edits on copies each reproduced that language's intact input byte for byte. The Moon warning explains why an author should act. The Git reader summary can make an author wrongly conclude that no revision is needed.

| Actual ordinary CLI output | First gap and reason | Writer's decision |
|---|---|---|
| Moon intact: QUD002 at 8:1 | False alarm on the forward reference. The summary wants an example from another world, expressly deferred to later chapters. | I added Io as an example on a copy. It answers a different question from the one the exercise teaches. Keep the signpost. |
| Moon deleted: LOD002 at 3:1, REF001 at 4:1, QUD001 at 6:1 | The first warning correctly identifies the missing one-rotation-per-orbit premise. The other two misdiagnose the exercise. | Restore line 3 of the intact text. Spelling out the referent of “this” at 4 merely restated the immediately preceding phenomenon. Repeating the exercise's goal at 6 delayed the demonstration. |
| Moon delayed: LOD002 at 3:1, QUD001 at 4:1 | Correct first gap and justification. The explanation is already at 4. Expanded summary lists the equality as needed there and never connects 4 back to 3. | Move 4 before 3. On a copy, inserting a new question before 4 interrupted the explanation and left the original consequence unsupported at first encounter. |
| Git intact: zero | Correct silence at 30. The summary identifies the snapshot rule at 28. | Keep both explanations and commands. The surprise sets up the apparent contradiction in the status listing. |
| Git deleted: zero | Silent miss at 28. Expanded summary credits the staging-time snapshot to the repeat-add instruction itself. Line 2 describes an intention but is labeled a worked example of staging the latest version. | Restore the snapshot and commit prediction before the command. A novice can type it without knowing what would happen if they skipped it. |
| Git delayed: zero | Silent miss at 28. The expanded summary cites the real explanation at 42–43 as connected premises, without identifying which earlier step they repair. | Move 42–43 before 28. The reader then knows what the second add changes before issuing it. |

Across the four altered inputs, the first gap had a correctly located and justified warning in **2/4**; the other **2/4** were silent. Of six ordinary warnings, **2/6** gave the right reason for the author's edit and **4/6** were false alarms, including one on intact prose. On edited copies three false-alarm interventions weakened pacing or diverted attention, while making the pronoun explicit had little effect. Across two delayed versions **0/2** summaries linked later support to the original gap. The deleted English summary treated the premise as missing and did not claim that the partner exercise repaired the lunar fact. In all Russian variants the previously stated purpose produced zero QUD001 warnings on repeat-add. The English exercise did draw a purpose warning even after the invitation to simulate the effect. [Purpose transfer on #168](https://github.com/kmmbvnr/brainlint/issues/168#issuecomment-7418073339)

These are six recordings across two edited source passages. The CLI used the built-in target reader in each language. The author judgments simulate a first-time learner with the goals frozen above; no human reader was observed. A contributor who already knows the index or only wants to copy commands has less need for the Russian bridge.

**Next test:** give new Git users the deleted and intact explanations, pause before the repeat-add command, and ask which version a commit would contain and why. Score the prediction and its explanation separately from following the command. [Git silent miss](https://github.com/kmmbvnr/brainlint/issues/213) · [Delayed lunar repair](https://github.com/kmmbvnr/brainlint/issues/211) · [Deferred comparison](https://github.com/kmmbvnr/brainlint/issues/212)

## Reproduce

Runtime `411c04f93e6b38c9c3c8c5639cf7d6d18c4b9453`. Fresh cache, gpt-6-luna, extract-v3. Calls/hits in intact, deleted, late order were 6/0, 5/0, 5/1 for English and 10/0, 1/7, 2/8 for Russian. Total: 29 calls, 16 hits, estimated USD 0.003351. Ordinary recorded findings matched the offline CLI for all six cases. Compact and expanded summaries were replayed offline. The original, altered texts and exact recordings have a [source and license manifest](../samples/published-bridges/README.md).

```sh
d=qa/samples/published-bridges/ru
BRAINLINT_OFFLINE=1 brainlint check "$d/late.md" --lang ru --backend replay --fixtures "$d/late.json"
BRAINLINT_OFFLINE=1 brainlint check "$d/late.md" --lang ru --backend replay --fixtures "$d/late.json" --reader-summary --explain
```

Substitute en/ru and intact/deleted/late for all comparisons.
