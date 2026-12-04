# Recovering the original Seedkit recording

**Functional verdict.** Explicit v2 recovery passed on candidate 2cbc8a8 and integrated main 3a485e8. On each revision, the full JSON from the partial mixed cache with v2 selected equaled the full JSON from a complete v2-only cache with v2 selected. Both contained 47 cache hits and zero calls. File names and contents in the source snapshots and scratch copies retained their SHA-256 digests across all 24 runs.

**First-use verdict.** From a terminal, the ordinary offline command stopped at the first missing response, named s2 and showed its source sentence. The instruction was “If the newer recording is incomplete, restart with BRAINLINT_OFFLINE_VERSION=extract-v2.” Adding that variable to the same command produced 27 lines of article diagnostics. Exit 2 meant replay failed. Exit 1 after recovery meant the check completed and found issues. I could recover without touching the cache. QA simulated this first-time user interaction.

| Scratch cache contents | Automatic | Explicit v2 | Explicit v3 |
|---|---|---|---|
| All v2 | Complete | Complete | Missing s1 |
| All v3 | Complete | Missing s1 | Complete |
| All v2 and only first v3 | Missing s2, v2 restart suggested | Complete | Missing s2 |
| Both complete | Complete | Complete | Complete |

Every complete run used 47 hits and zero model calls. Every miss exited 2. Between revisions, the explicit v3 reports matched. Integrated v2 added one equivalent-question history event at line 27 through the intervening question-ledger change. The partial-cache recovery comparison held on both builds.

Automatic mode reported extract-v3 in the JSON even on a v2-only cache. Selecting v2 explicitly reported extract-v2. A writer comparing recorded evidence needs its actual provenance. [Defect #166](https://github.com/kmmbvnr/brainlint/issues/166)

## Repeat locally

Use a scratch copy of each frozen #140 recording and the original author article. Unset the API key. From a directory without project configuration, run the commands below, first with `--format json` to compare the reports and then without it to follow the terminal instruction. The caches and article are private.

```sh
export BRAINLINT_CACHE="$scratch" BRAINLINT_OFFLINE=1
brainlint check "$article" --format json
BRAINLINT_OFFLINE_VERSION=extract-v2 brainlint check "$article" --format json
BRAINLINT_OFFLINE_VERSION=extract-v3 brainlint check "$article" --format json
```
