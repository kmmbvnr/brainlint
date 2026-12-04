# Does the #111 bridge check transfer to independent labels?

**It detected explicit contradictions more reliably than unsupported but plausible details.** On the 71 SNLI test pairs with recorded responses, the isolated #111 predicate agreed with the human entailment judgment on 66. A fixed lexical-overlap baseline agreed on 43 of those same 71. The gate accepted 5/24 neutral hypotheses, including a season and an activity absent from the supplied evidence. An affirmative predicate alone is insufficient to certify that an author supplied a premise. [Frozen protocol](protocol.md) · [Audit of all 16 earlier issues](inventory.md)

## SNLI paired results

We used 24 distinct test premises, each paired with one human-labeled entailment, neutral hypothesis and contradiction. The live predicate saw only the premise and hypothesis; 0.5 was the original #111 acceptance threshold. The local unigram baseline accepted if at least half the unique words in the hypothesis occurred in the premise. Neutral and contradiction both require rejection, but they test different errors. The sample tests inference under the corpus annotators' conventions. Multiple hypotheses share one premise.

| Method | Accepted entailments | Falsely accepted neutrals | Falsely accepted contradictions | Correct overall |
| --- | ---: | ---: | ---: | ---: |
| #111 Decisions predicate | 23/23 observed | 5/24 | 0/24 | 66/71 observed |
| Unigram overlap, identical observed rows | 15/23 | 10/24 | 10/24 | 43/71 |
| Unigram overlap, full selection | 15/24 | 10/24 | 10/24 | 43/72 |
| Exact equality or always reject, full selection | 0/24 | 0/24 | 0/24 | 48/72 |

The gate alone was correct on 25 paired rows; overlap alone on two. Both were correct on 41 and wrong on three. The gate got all three judgments right for 18/23 complete premise groups. The remaining group had two recorded judgments, both correct. One successful service call (zero-based publisher test row 1, entailment) lost its response during a local cache write. We preserved the preregistered ceiling of 72 requests. Depending on that missing prediction the full-selection score is 66–67/72. There were no refusals among the recorded responses.

- **Row 44:** The caption places someone in a resting posture. The hypothesis adds sleep. A common purpose for the posture was accepted as an observed event.
- **Row 62:** Outdoor play among leaves was accepted as sufficient evidence of a particular season.
- **Row 70:** General garden care was accepted as evidence of a specific task, removing weeds.

These are paraphrases of three neutral cases. They illustrate the distinction that mattered at the project-generator anchor in #124: a more specific success can be consistent with a reported observation without following from it. The other two disagreements also had neutral gold labels. Dataset judgments can be debatable, and these historical test items could have appeared in model training. The stronger result on contradictions does not establish equal precision on research conclusions.

## Separate local SciTail check

On all 2,126 official SciTail TSV test rows, unigram overlap accepted **557/842 entailments** and **302/1,284 neutrals** (1,539/2,126 correct). Exact text equality accepted two entailments and zero neutrals (1,286/2,126); always rejecting gave 1,284/2,126. SciTail uses retrieved evidence sentences and assertions derived from science questions, with crowdsourced binary support judgments. The overlap baseline here is our frozen unigram rule. The original SciTail software includes a trained n-gram baseline using additional features. No live SciTail inference was run. [Ai2 dataset card](https://huggingface.co/datasets/allenai/scitail) · [Authors’ implementation](https://github.com/allenai/scitail)

The official SciTail ZIP's README describes the labels and formats and requests scholarly attribution. It provides no dataset license. The GitHub model code has an Apache license; we could not verify equivalent permission for provider processing of the dataset's retrieved web sentences. We used only local counts. For the live run, the Stanford NLP Group explicitly releases SNLI under CC BY-SA 4.0, including Flickr30k captions. Credit: Bowman, Angeli, Potts and Manning (2015), and Young et al. (2014) for the captions. Only public eligible SNLI pairs were submitted. The committed records contain row identifiers, request hashes, model probabilities, token usage and timing. [Stanford dataset and terms](https://huggingface.co/datasets/stanfordnlp/snli/blob/main/README.md) · [SNLI paper](https://aclanthology.org/D15-1075/) · [Flickr30k source paper](https://aclanthology.org/Q14-1006/)

## Revised research decision

Keep #111's reproducible prefix and state-transition results at their original scope. The 42/42 result was a contextual retest on supplied labels after inspection. This replication used the **isolated** predicate on human-labeled English sentence pairs, without reader profiles or document history. It provides external evidence that the predicate outperforms simple overlap on this sample, alongside a concrete failure mode: it sometimes promotes an unobserved attribute, motive or event to evidence. Change the proposed integration test accordingly. Require matched neutral controls in which a single unsupported detail changes the inference and inspect the particular words that supposedly license that detail. A benchmark made up of intact cases and obvious contradictions would have hidden every observed gate error here.

A production decision still requires independent documents and reader-specific first-gap locations, with candidate-generation recall, correct explanations, repair links and false alarms reported separately. #119 and #124 retain their observed local failures. #49 has no independent transfer-task measure of mastery. #99 and #110 establish particular question-state errors, while this experiment provides no new closure labels. [#111 sequential results](../reader-selection/transitions.md) · [#119](https://github.com/kmmbvnr/brainlint/pull/135) · [#124](https://github.com/kmmbvnr/brainlint/pull/138)

## Cost and reproduction

For 71 recorded Decisions calls: 15,073 input tokens, median client latency 537 ms, estimated $0.0015073. The lost call has no retained billing record. Reserving $0.001 for it puts the conservative estimate at **$0.0025073 against a $0.10 cap**. Total: 72 requests on 72 preselected pairs. No paid calls for the audit inventory or local scores.

Download the Stanford test Parquet and Ai2 archive separately. The runner checks both hashes, reconstructs the frozen sample, validates request hashes and emits row-level predictions plus aggregate counts. PyArrow is an optional research dependency. Run in the project environment with it available; no unit test requires it. [Stanford test file](https://huggingface.co/datasets/stanfordnlp/snli/resolve/main/plain_text/test-00000-of-00001.parquet) · [Ai2 dataset ZIP](https://ai2-public-datasets.s3.amazonaws.com/scitail/SciTailV1.1.zip)

```sh
BRAINLINT_OFFLINE=1 uv run --with pyarrow python -m scripts.audit_reader_evidence /path/to/snli.parquet /path/to/SciTailV1.1.zip
```

[Scorer](../../../scripts/audit_reader_evidence.py) · [Recorded predictions and usage](snli.jsonl)
