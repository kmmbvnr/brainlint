# Which open questions matter to this reader?

In the recorded README, Brainlint tells the author to add two commands that are already present. Both become genuine omissions if the commands are removed, but the two warnings and their reader attribution stay the same. Supplying a correct closure can fix a shared question. The runtime still cannot express that one reader needs an answer and another can already proceed. These findings support testing two changes independently, with no change to the defaults from this study. [Issue and README control](https://github.com/kmmbvnr/brainlint/issues/278) · [Frozen judgments](protocol.md)

## Real README replay

The English README is public project text from bec9a56. Its 63 prose extractions were recorded with gpt-6-luna, effort none, extract-v3. The supplied replay file retains the sentence text, normalized extraction fields and recording metadata. We verified the projected QUD ledger against the original recording (SHA-256 a30dc31f197b22d58d94be33b839141167ed2e05f6291ed18e5e186233de5683). The markdown SHA-256 is cfca01248e778e0dffcdcf55650d01c3bf6878f7bef3e08133c1bc4c153b6ceb. This is historical text rather than the current README.

| Prose opener | Source evidence | What the practical reader can do with the original |
|---|---|---|
| L57, how to review this version offline | L60, `uv run brainlint check article.md --backend replay --fixtures review.json` | Replay this article with its recording |
| L65, how to select the older format | L68, `BRAINLINT_OFFLINE=1 BRAINLINT_OFFLINE_VERSION=extract-v2 uv run brainlint check article.md` | Select v2 when the available newer recording is incomplete |

The recording opens s47.q1 and s54.q1 at those cues. The next prose extractions, s48 and s55 respectively, propose closing them. The pipeline rejects both. At s48 it first drops a prerequisite whose proposed given is a paraphrase of the command rather than a grounded prior quotation. At s55 the remaining prerequisite has empty target and given fields. [Before/after extraction audit](../ordinary-command-evidence/README.md) The code blocks have source spans but no independent sentence steps. Subsequent prose extraction can receive a preceding block as context. In this fixed replay neither proposed closure survives as a link from the command to its question. Replacing both commands with help, or leaving both fences empty, leaves the original prose observations and line numbers intact. The experiment measures the downstream pipeline with those observations; it cannot determine whether a fresh extraction would recognize the edits.

All three variants produced 18 diagnostics with the default reader. Five questions survived at lines 9, 48 (two), 57 and 65. QUD002 advised answering each practical cue. At 57, QUD003 reported four open questions and told the writer to return to the timer at line 9. We repeated each run with the same four profiles, crossing practical/explanatory goal with absent/present knowledge of the two commands. All four inherited all five questions and both same-location warnings at 57. A known command can make a missing instruction unnecessary for one reader even though the source still lacks it. An unanswered explanatory question would need different evidence from the runnable command.

## Controlled sentence-by-sentence replay

One synthetic counter passage and its Russian translation ask how to clear the counter (line 1), why its value persists (5), who can authorize erasure (7), and when records are archived (9). The only changed sentence is at 3. Four readers share the same source, vocabulary, stereotype and thresholds. Explanatory readers need the reason for persistence. Operators need authorization, and only the operator unfamiliar with the reset procedure needs it explained. These are frozen judgments about these tasks. No people were observed.

| Line 3 and supplied extraction | Open count after each sentence, all profiles in EN and RU | First QUD002 location | QUD003 |
|---|---|---|---|
| Correct button plus grounded closure | 1, 0, 1, 2, 3, 3 | 5, for all four | None |
| Different button to display the value; no closure | 1, 1, 2, 3, 4, 4 | 1, for all four | L9, count 4, for all four |
| Button count only; no closure | 1, 1, 2, 3, 4, 4 | 1, for all four | Same |
| Correct button, same source, closure withheld | 1, 1, 2, 3, 4, 4 | 1, for all four | Same |

A supplied matching closure at 3 changes subsequent counts. With exact evidence present, the explanatory readers receive a useful first QUD location at 5, but the operators' first need is 7. In the different/absent variants only the operator unfamiliar with the procedure receives the correct first location. With a correct command and the closure withheld, no profile gets its first useful QUD location. Across the four conditions, first location agreed in 4/16 profile-condition slots in each language. Translations, prefixes, and paired profiles are repeated measurements of one setting. The position score excludes the quality of the proposed edit. Each of the four author questions remains legitimate to track as a feature of the text even when it does not block a reader.

## Independent QA

QA froze eight English/Russian passages about working copies, with four combinations of goal and prior per passage. We ran the ordinary CLI on all 32 before receiving the key. Four readings needed an edit: the operator lacked the command and saw a wrong or missing example. All four missed their first useful warning. The other 28 correctly stayed quiet. No QUD warning fired, so warning precision is undefined. The command section contained only four prose sentences, below the default five-sentence threshold. Silence had very different consequences for the 28 and the four.

The command question stayed in the final reader summary in 24/24 readings, including eight with the correct command. The explicit prose answer in the explanatory contrast closed in 8/8. On the real README, independent QA located the first QUD warning at line 9 on all six runs. Later, the line-57 edit was useful to a practical reader lacking the command on the help and empty variants, and redundant on the intact page. QA judgments describe simulated readers; the panels share a translated setting, and all non-README extractions here were supplied. [QA protocol](https://github.com/kmmbvnr/brainlint/issues/278#issuecomment-7431024188) · [Independent verdict](https://github.com/kmmbvnr/brainlint/issues/278#issuecomment-7431064503)

QA Codex supplied the original panel, configurations, records and judgments under CC0 on 2026-12-05. The bundled panel reproduced all 32 originally delivered CLI ledgers. The adjudication key is byte-identical to the frozen SHA-256 87034ec33e1e4186013b94069058ab03fa5f9f5ad5398c8e0cfa7a5d63caa8ae. [Inputs](qa-panel.json) · [Released key](qa-key.json)

## Where the behavior originates

1. `_TextState.advance` opens and closes questions for the text. `_grounded_answer` requires more than a bare close ID, but a shared topic reference or a supplied prerequisite can satisfy the guard. It does not establish which operation or result answers this reader. [Pipeline](../../../src/brainlint/pipeline.py)
2. Before each persona step, the pipeline replaces that reader's open questions with the shared pre-sentence questions. Finalization copies the same remaining questions into every state again. `OpenQuestion` holds identity, text and opener. It has no owner, goal match, applicable prior or answer span. [State](../../../src/brainlint/models.py) · [Reader outcome construction](../../../src/brainlint/outcomes.py)
3. The postpass reconstructs one open-ID dictionary across sections. At the configured threshold crossing it emits QUD003 to every reader. For questions left open at the end of an eligible section it emits QUD002 at the opener to every reader. Personal overlays or goal changes cannot affect those branches. An outstanding author question can drive a warning for an unrelated reader. Section size and threshold crossings also affect visibility. A short passage may leave an open question in the summary without any ordinary warning. [Postpass](../../../src/brainlint/rules/postpass.py)

## Next experiment

Keep each author question and its opener in the common discourse history. First test grounding the answer to the requested task, with its exact source span and result. Score correct, wrong-operation, empty and paraphrased answers. A runnable example may supply an operation while leaving its reason unexplained. Identify whether a failure first occurs when extracting an answer or when checking its source.

Separately test whether a question is needed for the reader's next step. A candidate assessment needs a cited goal or a specific applicable prior; when evidence is insufficient, record uncertainty. Check all four goal/prior combinations on unchanged observations. Count personal unresolved needs for reader-specific advice, and retain an author's open rhetorical question even if no reader needs an edit there. Preserve explicit unanswered questions for experienced readers whose prior concerns a different task. Score earliest useful advice, unsupported dismissals and missed questions against independently frozen cases before considering a product change.

## Reproduce

From the repository root with the project interpreter active, run `PYTHONPATH=src python docs/research/question-ownership/replay.py > ledger.json`. The script uses Git to read the historical public README and launches the ordinary CLI in offline replay mode. It emits the QUD warnings and each reader's open list for six README runs, all 48 prefixes of the controlled passages and 32 independent QA runs. Review the per-reader lists and the evidence lines together. All captures used runtime a76543c, with zero model calls.
