# Which inputs survived a partial batch?

**Functional and writer verdict: PASS** on revised 8b7f7fd and integrated e3cd5fa. Both successful same-basename files replayed through all six relative, absolute and changed-directory invocations. Each repeated sentence retained the correct file-specific interpretation. The completed rows and Decisions exactly matched the independent successful recordings. Moving the files to new locations is outside this resolved-path guarantee.

On first candidate 46a2bfe, a failed middle input no longer contaminated either successful recording. The submitted candidate still required the exact original spelling of each successful path. I reproduced failures with absolute paths and from a different working directory.

## Method

All checks used the ordinary CLI, offline, on scratch caches. I repeated the original #181 mixed v2/v3 input: a complete two-sentence file, then a second file sharing its first sentence but missing its second response. I separately created two directories, each containing a different guide.md. The first guide inspects a ticket, the second an envelope. Both then say “Write down its number.” Supplied cache responses for that sentence refer to the ticket or envelope according to the prefix. The middle file inspects a badge, receives its own RED002 decision, then misses the next extraction. All added responses were synthetic test data. No production call or private source was needed.

| CLI input | Exit | Completed texts | Saved rows and evidence |
|---|---:|---:|---|
| Exact #181 success/failure | 2 | 1 | Two rows, v2 then v3. The repeated first sentence from the failed input is absent. |
| Left guide only / right guide only | 0 each | 1 each | Two rows and two Decisions responses per guide. |
| Left guide, failed badge, right guide | 2 | 2 | Four rows in order. All four Decisions entries match the union of the separate successes. The failed badge’s distinct decision is absent. |
| Only failed inputs | 2 | 0 | Zero rows, zero Decisions, empty source. |
| Legacy single-file event-loop fixture | 1 | 1 | All 13 original diagnostics survived, including the README’s 17:1 example. |

On each successful batch replay, I re-recorded the result and inspected the repeated sentence's actual extraction. The ticket guide retained the ticket claim. The envelope guide retained the envelope claim. A matching basename alone is insufficient for choosing the right evidence.

To check the same pattern locally, set BRAINLINT_OFFLINE=1 and BRAINLINT_CACHE to a scratch cache with the necessary prefix responses. Run `brainlint check left/guide.md middle.md right/guide.md --config config.yaml --format json --record batch.json`, then run each successful input individually with `--backend replay --fixtures batch.json` and the same config. Exit 2 and stderr identify the failed file. The recording lists the completed inputs. Preserve stderr or the input list if you need to reconstruct which files failed.
