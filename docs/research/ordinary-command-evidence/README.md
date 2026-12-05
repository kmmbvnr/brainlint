# What the ordinary question check can see in a command

The historical README already has proposed closure IDs for both command questions. It loses the first candidate's grounding **before** the question-answer check, and accepts neither proposal. In ten fresh whole-article EN/RU command variants, changing the order, operation or owner changed the raw text and the code visible to a future extraction. Replaying the original observations produced exactly the same substantive inputs to the closure check within each family. There was no question candidate for either practical task.

**Decision.** Keep #308 open. Ordinary recorded observations do not support a general operand-role verifier on these examples. We stopped before adding program-specific vocabulary, an alias dictionary or a rule that treats the presence of a command as an answer. This study tested the actual inputs to the normal check. Earlier studies tested a source-field scorer with supplied roles and a separate model prompt that emitted roles. [Previous prospective comparison](../question-answer-grounding/pilot/README.md) · [Frozen audit protocol](protocol.md)

## Where the README loses the answer

| Original question | Raw observation on the next prose sentence | Evidence at the closure check | Ordinary advice |
|---|---|---|---|
| L57, s47.q1, how to review this version offline | After the command at 60, s48 proposes closing s47.q1. Its prerequisite refers to `review.json` as the fixture for the offline review. | The prerequisite's proposed given describes the command in prose. The grounding check looks for that wording in prior claims/prose, not the actual fence's argv. It drops the prerequisite. The remaining claim says that the recording must cover the checked sentences. The proposed ID is rejected. | QUD002 at 57 asks for an answer already present, and QUD003 asks the writer to return to the earlier timer example. |
| L65, s54.q1, how to select an older recording | After the v2 command at 68, s55 proposes closing s54.q1. Its source tells the reader to select v3 instead. | The stated prerequisite says a version can be specified, with empty target/given. The claim and references do not establish how to select the requested older version at that location. This proposed ID is also rejected. | QUD002 at 65 asks for an already illustrated operation. |

The first QUD finding across the whole README is at line 9. We changed only line 60 in five runs with the same real extract-v3 records. Original and an equivalent option ordering correctly bind the article path to `article.md`, backend to `replay`, and fixture to `review.json`. Swapping the path and fixture binds them oppositely. Replacing the call with `init` selects another operation. The empty block has no command. We checked the four nonempty argv lists with Brainlint's actual argument parser, without running the reviewed commands. This separates what the program syntax can establish from the linguistic link to the reader's question. The parser supplies no such link.

The original raw observation contains useful partial semantics (the filename and its intended fixture role). It does not supply exact source-backed operation and ordered arguments independently for both request and answer. The same raw observation, including its proposed fixture role, is replayed even on the swapped version. Treating the ID or paraphrase alone as proof would close the wrong answer. All five final QUD lists, first advice and remaining questions are identical. This corrects the earlier research statement that no close was proposed. The measured failure to close remains. [README recording and original experiment](../question-ownership/README.md) · [Extraction/grounding pipeline](../../../src/brainlint/pipeline.py)

## Independent full-document test

QA changed only existing fenced lines in the English D9 composite-index article (line 71) and the Russian Git rebase article (lines 26–28). Each family contains an original and four counterfactuals. Only the two unchanged documents have recordings collected against those exact bytes. The other eight reuse the original model observations without any replacement annotation. QA froze adequacy, operation, order/owner and equivalence judgments separately from our boundary traces. [Released judgments and comparison](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431627008) · [Released source edits](public-patch.json)

| Per family, five variants each | English SQL | Russian Git | English historical README |
|---|---:|---:|---:|
| Distinct full source hashes | 5 | 5 | 5 |
| Distinct sequences of fenced code passed to prose extraction | 5 | 5 | 5 |
| Distinct sequences of returned ordinary observations | 1 | 1 | 1 |
| Distinct full closure-check traces, including offsets | 3 | 1 | 3 |
| Distinct closure-check traces with location offsets removed | 1 | 1 | 1 |
| Distinct first plain advice / first QUD / final question lists | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |

When earlier code changes length, otherwise identical spans can move. The trace removes only span fields for the semantic comparison. Literal observation surfaces, question IDs, non-location content and accept/reject outcomes remain in the hash. In particular, SQL keyword capitalization and the reversed column order both produce different raw source from the original. They need different adequacy judgments even though the ordinary check receives the same work-relevant data.

The SQL article asks about indexes elsewhere but opens no question for the specific order/owner task at 71. Its first QUD002 is at 21 about what an index changes. The Git article opens no recorded question at all. Its first diagnostic is QUD001 at line 1 and it has no QUD002/003. Consequently, there is no ordinary candidate on which to check the operation for either edited fence. A verifier requiring an observed operation, question link and argument bindings must abstain in all ten. This is a feasibility result at the input boundary; we did not substitute perfect observations or ship an alternative guard.

QA judged two acceptable demonstrations per language: SQL keyword case is immaterial here and Git checkout of the existing feature branch is equivalent. Reversed columns, other SQL table/operation, swapped branch/base, merge and status are incorrect. Measured against the implicit tasks, leaving the text alone was appropriate for 4/4 adequate versions. The ordinary advice suggested **0/6 needed corrections**. The abstaining verifier accepted **0/4 real demonstrations**, with zero false closures. No candidate existed to close, so silence does not count as understanding. Using different flags, case or aliases is not evidence of failure by itself. [Independent verdict](https://github.com/kmmbvnr/brainlint/issues/308#issuecomment-7431627008)

## Existing coverage and limits

Across the 12 ordinary D9 replays, the observations proposed 62 prose question openings; 23 proposed closures of current questions reached the guard, and five were accepted. These are proposal counts, not question-quality labels. A positive control is the English index article's actual answer to what happens without an index: the source says the database may check each row; s5.q1 was accepted and did not remain open. The concurrency article's explicit explanation that tasks take turns also closed the parallelism question. These are ordinary recorded answers, not manufactured closure claims.

The normal gate on runtime 8405708 still has 6 hard QUD002 hits, 0 misses and 28 false positives, and 3 QUD003 hits, 0 misses and 3 false positives. D9 has 330 findings, 1/32 exact rule-and-line matches and 14/34 overlaps. No product change, new model request, or updated baseline. #315 asks which reader currently needs an answer after the text's answer evidence is available; changing a reader's goal cannot reconstruct a missing command-operand observation. The new result concerns **two implicit tasks and one explicit README command**, not every command or future live extraction.

## Reproduce offline

From the repository root with the project interpreter active, run:

```sh
BRAINLINT_OFFLINE=1 PYTHONPATH=src python docs/research/ordinary-command-evidence/audit.py > ledger.json
BRAINLINT_OFFLINE=1 PYTHONPATH=src python -m tests.quality_gate
```

The audit uses the ordinary CLI with the public recorded fixtures and observes the extraction and closure calls without replacing their results. It reconstructs the full D9 articles from the repository and QA's compact patch. Output SHA-256 `6fd4ad1a2976b4501da1cec85ebbd536a76df99f1f47c9c90dca12a25ff16c9a` also matches the locked pre-adjudication run on QA's separately materialized full articles. [D9 source and recording provenance](../../../qa/reports/d9-evaluation/README.md)
