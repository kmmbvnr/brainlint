# Does a stated purpose explain the next operation?

Defer the proposed change to QUD001. The baseline still warns at 3:89 in the English README after the author has already explained why a reader would use Brainlint. Both candidate rules removed that warning. Both also suppressed a justified warning when an operation could not accomplish the stated task. [Product issue #168](https://github.com/kmmbvnr/brainlint/issues/168)

| Rule evaluated | Expected warnings retained (18) | Expected quiet cases quiet (7) |
| --- | ---: | ---: |
| Baseline | 18 | 0 |
| Shared subject and object, 60da7fb | 12 | 7 |
| Shared references and selected operation patterns, dd5f032 | 16 | 7 |

The first candidate treated weighing a card as a way to translate its text. The second distinguished translation from weighing, but checking consecutive page numbers still counted as a way to detect a missing signature. The difference is what the reader wants to establish about the page. Knowing that the same tool operates on the same page does not tell the reader whether the signature is present. Independent QA reproduced the distinction in English and Russian. [QA #186](https://github.com/kmmbvnr/brainlint/issues/186)

The recorded README prefix supplies a claim, followed by a mechanism with references to the same tool and tutorial. The extraction contains sentence text and atomic claims, but has no structured relation between the desired outcome, the property observed by the mechanism, and the entity bearing that property. A future extraction experiment could request those three pieces with source spans as the reader progresses, and abstain when the link is ambiguous. Evaluate on unfamiliar paired goals with the same object and operation before proposing another suppression rule. The current product bug remains open.

## Reproduction

From the checkout run `BRAINLINT_OFFLINE=1 .venv/bin/python docs/research/purpose-before-mechanism/replay.py`. It reports the final sentence's QUD001 candidate against each frozen judgment and exits 1 while any mismatch remains. The baseline matches 18 of 25. To evaluate a historical candidate, point `PYTHONPATH` at that revision's isolated `src` directory when running the same script.

The two README extractions come from the production extract-v3 recording. The other 24 cases use supplied extractions to isolate the rule, including the bilingual QA page-checker pairs. Counts describe these controls only. On the full recorded README, both historical candidates removed just the opening QUD001 and retained the other 14 diagnostics. The study leaves the production rule at baseline.
