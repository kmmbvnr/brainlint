# Reading the README as a first-time writer

**Functional verdict.** PASS at submitted db9d949 and integrated bec9a568. A clean checkout, Python 3.12.13, uv and no API key were sufficient. The two printed commands produced 13 findings, including the quoted LOD002 at 17:1. The first installation used the network. The example check used its bundled extract-v2 responses and computed rules. A blank replay input exited 0, the demo exited 1 and the own-article command without a key exited 2 with setup guidance. All local README links resolved on the merge.

**Editorial verdict.** Before running the command, I expected to locate the first unexplained result in a tutorial and decide whether to move its explanation. I could do that from the README. A junior who knows callbacks but expects a zero-delay timer to run immediately can now predict the order before seeing the result. The baseline article also works for a reader who enjoys a prediction followed immediately by the explanation. An experienced reader needs neither an extra introduction to JavaScript nor two copies of the same explanation. These are QA reading judgments.

## The example and the edit

I started with snapshot SHA-256 c508a18354d56a1ef1895aed137c10e491cd7a5a87cd0247079519a214712804, a clean source export, empty dependency and brainlint caches and no key. I ran:

```sh
uv sync
uv run brainlint check examples/en/event-loop.md --config examples/en/brainlint.yaml \
  --fixtures examples/en/fixtures/event-loop.json
```

The source at 17:1 reads `This prints "now" first.` The queue explanation follows on the same line. The command reproduced the quoted warning verbatim. I repeated the first-use path on the submitted and merged README (SHA-256 cfca01248e778e0dffcdcf55650d01c3bf6878f7bef3e08133c1bc4c153b6ceb). Its changes to shell keys, complete-cache recovery and optional requests leave the offline example intact. A writer can supply their own Markdown directly, and the default backend requires credentials for new extraction. The version selector and the complete recording prerequisite also match the independent [cache recovery trial](offline-recovery.md).

I replaced both original sentences at line 17 with the README’s proposed wording. Running the actual JavaScript printed `now` then `later`. The edit puts completion of the current script before the callback and connects that ordering to the output. It preserves the result.

| Fresh extract-v3 check | Calls / hits | Input / cached input / output tokens | Result at line 17 |
|---|---:|---:|---|
| Original article | 10 / 0 | 14,088 / 10,340 / 1,468 | Silent at 17:1. LOD002 for target and expert and LOD003 for novice at 17:26, on the explanation. |
| Edited article | 5 / 5 | 7,334 / 5,170 / 646 | Two novice MIS001 findings, at 17:1 and 17:38. The second asks for the explanation the sentence just gave. |

Both used the same three English example profiles, gpt-6-luna, reasoning none and computed rules. Each returned nine findings overall. The first edited sentence alone can still leave a novice uncertain. Following the second warning by repeating the reason would make the passage worse. The writer-facing example is reproducible, while fresh extractions on the original and edited article give different advice. Combined estimated cost was USD 0.00180330. [Misconception finding #171](https://github.com/kmmbvnr/brainlint/issues/171)

## Complete README audit

I matched the Markdown bytes to Git, compared each sentence with its extraction in order, independently reran Airlint with its English rules backend and replayed both complete Brainlint recordings. The full Airlint output and Brainlint diagnostics matched the developer’s saved reports.

| README | Source sentences extracted | Airlint findings | Brainlint findings |
|---|---:|---:|---:|
| Baseline 88895fa | 180 | 21 | 51 |
| Submitted db9d949 | 63 | 2 | 15 |

The original opening introduces reader models and types of overload before giving a writer a concrete decision. The revision gives the example before the optional settings. That change makes the next action easier to find. I would keep the short credential and billing instructions even though Airlint flags the cadence around line 41. I would also keep the purpose sentence before the mechanism at line 3. Its QUD001 is tracked in [#168](https://github.com/kmmbvnr/brainlint/issues/168). The reduction in counts includes material moved into the linked reference.

Both fresh article recordings replayed on the merge with identical diagnostics. From the repository root:

```sh
d=qa/samples/readme-event-loop
uv run brainlint check examples/en/event-loop.md --config examples/en/brainlint.yaml --backend replay --fixtures "$d/original-record.json"
uv run brainlint check "$d/edited.md" --config examples/en/brainlint.yaml --backend replay --fixtures "$d/edited-record.json"
```
