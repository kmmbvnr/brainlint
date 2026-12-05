# Can a reviewer find a structural answer without a supplied candidate?

**Automatic binding worked on the two fresh command families. Keep it in research.** The independent reviewer found every valid answer on the fresh 16-reading panel, rejected every nonanswer and returned a useful first action on 16/16. On the earlier public controls it accepted five nonanswers, including four commands it simultaneously told the writer to correct. The closure flag is unsafe as an unconditional state update. [Signed independent verdict](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431877916)

| Fresh, independently frozen | Ordinary CLI replay | Automatic prefix reviewer |
| --- | ---: | ---: |
| Verified answers closed | 0/6 | 6/6 |
| False closures | 0/10 | 0/10 |
| Useful first corrective edit | 0/10 | 10/10 |
| Deserved keep at first action | 5/6 | 6/6 |
| Correct first action overall | 5/16 | 16/16 |

The reviewer scored 8/8 first actions in each language. All six accepted spans matched the frozen evidence exactly. On four wrong-operation or wrong-file examples it identified the faulty command and gave a specific correction. For example, ordinary sorting omitted deduplication; the reviewer advised adding `-u`. On another reading it changed word counting to newline counting. A topical heading supplied no executable evidence. For each language's how-to, the answer remained open before the command and closed with an exact citation after it appeared. For each why question, the runnable command alone left the mechanism open, and the later explanatory sentence supplied the answer. These before/after pairs test availability at successive checkpoints. They do not show that the reviewer can automatically discover a blocked earlier task and prescribe moving a future answer there.

Output formats revealed the two arms to QA. The frozen key preceded reviewer output. These are 16 matched readings across two task families, not 16 independent domains. The README and 24 development controls are reported separately below. No golden or D9 production acceptance criterion is satisfied by this research-only comparison.

## Method

The automatic reviewer received the question, reader task and visible Markdown only. Each reading started a fresh GPT-6.2 Sol Codex CLI session with low reasoning effort, through ChatGPT login. The 42 sessions completed and produced parseable responses, with no observed tool calls, retries or paid API calls. This consumed subscription capacity. The reviewer saw neither the scoring key nor another checkpoint from the same reading. No reviewed passage was changed between arms. Answers needed a unique literal quote in the visible text. The offline scorer resolved its half-open Unicode span. Independent QA judged whether the quote actually supported the requested operation and target. [Frozen protocol](protocol.md) · [Exact prompt](prompt.txt) · [Source of the fresh panel](https://github.com/kmmbvnr/brainlint/tree/1987097/docs/research/question-answer-grounding/prefix-panel)

The ordinary arm used integrated revision b508c78. The 16 new public prefixes and 24 prior public controls came without extraction recordings. We supplied each split prose sentence as a claim, or an explicit question as an opener, and kept ordinary settings, source layout, question tracking and rendering. No closure was injected. The two README runs used the original extract-v3 recording. The reviewer was asked about a particular question; the CLI's first displayed edit could concern any part of the document. This experiment tests a question-conditioned reviewer. It does not measure autonomous question discovery, fresh extraction, or production writer improvement.

## Previously published controls

On the 24 earlier public QA questions, the model closed **8/8** verified answers and **5/16** nonanswers. Ordinary replay closed **0/8** answers and **0/16** nonanswers. The author-facing choice differed from the internal status: the model kept all eight correct answers and requested a change on 15/16 nonanswers. Four false closures nevertheless came with sensible corrections to reversed arguments, the wrong operation or the wrong participant. A state consumer that trusts the closure flag could discard the very need the writer is told to address. Another answer was inferred from general command syntax even though the requested demonstration was missing. The ordinary CLI asked for an answer on 7/16 nonanswers and 4/8 correct answers. Against the independent first-action rubric, the reviewer scored 23/24 and the CLI 5/24. Six CLI requests for an answer missed the concrete correction to a wrong command. These are keep/edit counts; the original key judges closure, not the precise wording of every edit. [Published pilot inputs and judgments](../question-answer-grounding/public-pilot/README.md)

On the original README, the model found and cited the two actual executable commands at lines 60 and 68 and advised keeping them. The first binds an article path, the replay backend and a fixture. The second selects the older version for an offline run. At their respective checkpoints the ordinary CLI kept both target questions open and asked for answers at lines 57 and 65. Its first overall finding in each run was an unrelated QUD001 at line 3. On full-document replay the recorded prose steps s48 and s55 propose the corresponding close IDs, but the normalized evidence reaching the guard fails to establish the executed operation. A paraphrased given is discarded for the former, and the latter lacks a grounded target/given pair. The current feasibility trial changes neither the guard nor the public regression counts. [Recorded input-boundary audit](../ordinary-command-evidence/README.md)

## Offline replay

The 16 independent CC0 cases were authored by QA Codex (GPT-6 family) on 2026-12-05. They distinguish how-to commands from causal explanations and vary target, operation, document structure and whether a later answer has actually appeared. The earlier pilot's CC0 authorship and release are recorded in its manifest. The README is public project documentation at bec9a56. The [responses](responses.json) preserve the exact returned text from all 42 independent sessions. The replay reads the two public panels and the frozen first 69 README lines from this tree. Run it from the repository or archive root with the project dependencies installed. It needs neither Git history nor model access.

```sh
PYTHONPATH=src python docs/research/automatic-structural-answer/replay.py /tmp/brainlint-308-results.json
shasum -a 256 /tmp/brainlint-308-results.json
```

Expected output SHA256 is b195ec37a999f14a13c35a6acd87b9f578feb78b9e0a1214e30c71face1cac6f. The score key is unnecessary for replay.
