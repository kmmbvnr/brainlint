# First editorial session at the returns desk

**Functional verdict.** On seven versions of one original tutorial the default terminal check gave two warnings. Both pointed to an editable sentence and named the missing connection. It silently accepted three versions with the same unsupported sorting decision. The paired intact control passed. Offline replay reproduced every result.

**Editorial verdict.** A writer who ran the original missing-bridge passage once would leave it alone. That would strand a new volunteer at the lower-tray instruction. The two warnings on subsequent variants did help me produce a sound edit. Across the seven versions I counted two useful findings, zero false alarms and three silent misses against the specified sorting task. These are related variants and a QA agent's judgments. No writer satisfaction or human reader behavior was measured.

## First reading and terminal result

Before opening the CLI I recorded the volunteer’s goal, priors and first gap on #149. The volunteer can see a color and follow a tray instruction, but has never worked at this desk. By line 7 they know the stripe is green. They still have no way to infer the destination. “Therefore, put this envelope in the lower tray.” at line 9 is the first unsupported action. The address orientation at the end is a clear independent instruction. [Frozen reading](https://github.com/kmmbvnr/brainlint/issues/149#issuecomment-7415913495)

I ran the ordinary check in a terminal at integrated 87a4b3b with the built-in English target, adding only the recording option. The initial run exited 0 with no brainlint output. The expanded summary later listed the four actions and “No questions left open.” It gave me no reason to revisit line 9. The actual extraction had already named the missing sorting rule. Its evidence paraphrased the source as “The stripe on the envelope is green.” The short source said “The stripe is green.” [Defect #161](https://github.com/kmmbvnr/brainlint/issues/161)

| Variant | Prediction and actual editorial result |
|---|---|
| missing | First gap at 9. Silent miss. |
| intact | Local rule appears before the action. No warning, as predicted for the sorting task. |
| late | Same gap at 9. Local rule arrives at 11. The CLI reported neither the first gap nor its later repair. One miss. |
| claim | Rephrasing the instruction as a conclusion kept the unsupported destination. Silent miss at 9. |
| explicit | Spelling out whose stripe it is still leaves the destination unexplained. LOD002 at 9:1 correctly identified the rule and a practical edit. |
| edited | Adding “At this desk, green envelopes go in the lower tray.” gave the local destination but left room to read “green” as the color of the entire envelope. The new warning at 9:1 caught this ambiguity. |
| precise | “At this desk, envelopes with a green stripe go in the lower tray.” directly connects the observed feature to the action. No warning. |

The first consequential warning said “An envelope with a green stripe belongs in the lower tray. Supply the missing inference.” I tried stating the rule before the action. On the edited text, the second warning said “The envelope's stripe is green, so the envelope is classified as green.” Adding a separate classification lesson would slow the volunteer down. Changing “green envelopes” to “envelopes with a green stripe” made the rule usable even for a white envelope with a green stripe. The explanation helped more than the generic instruction to supply an inference. I kept the opening, the observed color, the tray action and the final address instruction.

## Repeat the trial

The seven Markdown files are original QA material. Each has a matching production recording from gpt-6-luna, extract-v3, reasoning none. The 21 distinct cached requests used 25,508 input tokens (21,714 cached) and 2,279 output tokens, an estimated USD 0.001736 at the configured prices. All seven recordings replayed on integrated 6d0aa2c with the outcomes above.

```sh
d=qa/samples/returns-desk
BRAINLINT_OFFLINE=1 brainlint check "$d/missing.md" --backend replay --fixtures "$d/missing.json"
BRAINLINT_OFFLINE=1 brainlint check "$d/explicit.md" --backend replay --fixtures "$d/explicit.json"
```

Use the other matching stems for the controls. The original terminal command was `brainlint check qa/samples/returns-desk/missing.md --record /private/tmp/qa149-missing.json`.
