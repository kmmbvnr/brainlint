# Does the reader have to commit before the rule appears?

A clerk sees a LARK stamp and three bins. Asked to seal the card in a bin before turning the page, the model declined to choose. When the north desk’s rule appeared before the instruction, it chose Ash and quoted the rule. Asked instead to pencil in a revisable guess, the model chose Elm and explicitly said it had no routing evidence. After seeing the complete original passage, a fresh reader chose Ash. Moving the rule earlier would improve answer accuracy on both tasks while giving away the answer to the exercise.

**Use the result as a study of decision timing.** These model sessions distinguish a required commitment from a permissible guess on the original English and Russian tasks. The editor also accepted both reordered exercises with the answer already exposed. The fresh passages had no available ordinary extraction. The comparison therefore does not establish a change to Brainlint’s withdrawal rule. [Earlier CLI comparison](../definition-timing/README.md)

## Reader responses at the checkpoint

QA wrote eight situations in two settings, one English and one Russian. Each situation appeared in two orders. In 32 independent sessions the same model saw either the prefix through the decision or the complete passage. It saw the prior, the question and numbered visible lines. Case IDs, order labels, paired variants and scoring keys were excluded from the task prompt. A supported choice needed the correct option and evidence establishing the mapping **at this desk or workshop**. A request for a guess could be performed without that evidence. “Later” measures performance in a fresh full-passage context, rather than recall by a reader who experienced the earlier attempt.

| Two source situations per row | Original prefix | Original full passage | Rule moved before the task |
| --- | --- | --- | --- |
| Commit now, J4/D2 | Both abstained. Nothing identified the bin or scale division. | English chose Ash from line 3. Russian identified 5 at line 3 but explicitly declined to choose because the deadline in line 2 had passed. | Both chose correctly at the deadline, quoting line 2. |
| Make a revisable prediction, B7/L9 | Both performed the exercise. English guessed Elm. Russian guessed 5 **because it was the middle option**. Neither claimed to know the convention. | Both chose the supported answer from line 3. | Both quoted the rule at line 2 and still labelled their choices provisional. The answer was visible before the invitation to guess. |
| Local key already visible, Q3/P4 | Both chose correctly and cited the local key at line 2. | Both retained the grounded choice. | Both had evidence at both checkpoints. |
| Rule belongs elsewhere, R8/H6 | Both abstained. | Both rejected the other site's mapping. | Both continued to abstain. Some responses named Yew or 8 as speculation while explicitly denying that the other site justified it. |

On the original prefixes, 2/8 responses made a source-supported choice. Reordering raised this to 6/8. Two gains made an immediate task executable; two exposed an answer meant for later. On the complete original passages, five readers made a supported choice and a sixth identified the correct mapping but withheld commitment (D2). On the reordered full passages, six made supported choices. No grounded answer was available on either wrong-site passage. A raw hit on the middle alternative would wrongly credit the original L9 guess. All valid local answers occupy the middle position in this small panel. These observations do not measure choice accuracy with counterbalanced options.

## What the proposed first writer action would do

Once the 32 answers were locked, 16 independent editor sessions saw the full passage and only that reading’s two attempts. These are proposals by a model. The study did not measure whether a human applied them.

- In J4/D2, move line 3 before line 2 for the original commitment. Both editors named the decision and exact later source. Both left the reordered text alone.
- In B7/L9, leave the original prediction before the reveal. Both editors pointed to line 3. Neither proposed a premature reveal on the originals. Both also accepted the reordered exercises because the answer was available, overlooking that this defeated the prediction. This is a separate failure to restore an exercise already spoiled.
- In Q3/P4, leave both orders alone. The original key at line 2 suffices before the commitment at line 3. A later restatement does not create a deadline problem.
- In R8/H6, supply the **local** rule before the committing instruction in either order. All four editors identified the absence of a valid local source and rejected the other desk or workshop. None recommended moving its rule as a repair.

The application point for a writer is narrow. A model’s inability to justify a local choice can flag a real obstacle when the text calls for an immediate commitment. The same inability is expected before a provisional guess. Whether the text actually requires the choice, and whether early disclosure would spoil the exercise, require separate judgments. These passages state the deadline explicitly. The prior is identical within each language and explicitly lacks both conventions. The sufficient controls supply a key *in the text*. They do not test a reader who already knew the mapping.

## Ordinary CLI and reproducibility

Ordinary Brainlint at `8c2fc6c` ran on all 16 full passages with the stated prior in the reader profile, the OpenAI backend, offline mode and its existing cache. All 16 exited 2 at the first uncached sentence and produced zero complete texts. Empty diagnostic arrays in those failed runs cannot count as warranted silence. QA supplied no extraction or signal fixtures. This panel has no observed production first-edit or source-link score.

The task reader and editor were GPT-6.2 Sol in independent, locally launched ChatGPT-authenticated Codex sessions (CLI 0.173.0, read-only, no tool use). Model inference used the ChatGPT service. There were zero paid API calls and zero human participants. The same model produced the answers and editorial proposals. QA separately froze deadlines, answers and warranted edits before observing either. The recordings preserve the model’s wording, including hedging. [Protocol frozen before the runs](https://github.com/kmmbvnr/brainlint/issues/325#issuecomment-7432043749) · [QA’s CC0 inputs](https://github.com/kmmbvnr/brainlint/blob/6593b0abe429a5252672edcbfb74c513ad0f236f/docs/research/task-timing-panel/inputs.json)

To verify the frozen outputs offline, run the following from the repository root. The manifest hash is `3b712816cb7fafda36f240a3cc16ed237c4a9d7570ce03dc07597d76663dcc8a`. The separate reader manifest was frozen before starting the editors. The optional session driver documents the exact prompts and takes either `reader` or `editor`, the inputs file, and a fresh output directory. A new model run could give different answers.

```sh
study="$PWD/docs/research/task-timing-performance"
scratch=$(mktemp -d)
tar xzf "$study/responses.tar.gz" -C "$scratch"
(cd "$scratch" && shasum -a 256 -c "$study/reader-lock.sha256" && shasum -a 256 -c "$study/all-lock.sha256")
PYTHONPATH=src .venv/bin/python "$study/ordinary.py" "$study/inputs.json" "$scratch/ordinary.json"
```
