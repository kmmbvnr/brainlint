# Which recordings supplied the evidence?

**PASS on #182 head 72e454b and integrated main 05b6b19.** For a completed article, a writer can now identify the actual extraction versions from CLI JSON and from its recording independently. I compared each recorded row’s raw response and version against the files in the scratch cache. Every complete Seedkit check reproduced all diagnostics of the corresponding #158 recording, including coordinates and messages, with 47 hits and zero calls.

| Scratch recording / selector | CLI result | Saved evidence |
|---|---|---|
| Complete v2 / automatic or explicit v2 | Exit 1, extract-v2, 47 v2 hits | 47 v2 rows |
| Complete v3 / automatic or explicit v3 | Exit 1, extract-v3, 47 v3 hits | 47 v3 rows |
| Both complete / automatic | Exit 1, extract-v3, 47 v3 hits | 47 v3 rows |
| Both complete / explicit v2 | Exit 1, extract-v2, 47 v2 hits | 47 v2 rows |
| Complete v2 + first v3 / automatic or explicit v3 | Exit 2, miss s2, zero completed texts | One v3 row, empty source |
| Same partial cache / explicit v2 | Exit 1, extract-v2, 47 v2 hits | 47 v2 rows |
| Complete v2 only / explicit v3 | Exit 2, miss s1, zero completed texts | Zero rows, empty source. Header gives the requested version. |
| Compatible two-sentence control / automatic | Exit 0, mixed, one hit per version, zero calls | First row v2, second v3 |

I constructed the last cache from one existing public v2 response and one public v3 response under compatible test request keys. The ordinary CLI then used both real lookup paths without instrumentation. This controls for actual mixed hits. Simply storing both versions usually yielded 47 v3 hits on the sealed article. Digests of paths and bytes for the four source snapshots and their copies matched before and after the checks.

## Writer check

With the original article available locally, use a scratch copy from #158 and run:

```sh
BRAINLINT_OFFLINE=1 BRAINLINT_CACHE="$scratch" brainlint check "$article" --format json --record "$recording"
```

Read `texts[0].summary.llm.prompt_version` and `response_versions` for the label and counts. In the recording compare `recorded_with.prompt_version` and each extraction’s `prompt_version`. Add `BRAINLINT_OFFLINE_VERSION=extract-v2` to recover the complete older run. On an error, inspect the exit code and completed texts before interpreting a saved header.

In a separate batch, the CLI completed a two-sentence file and stopped at sentence two of the next file. JSON correctly named only the completed file. The saved fixture also named only that file but included three extraction rows, including one from the unfinished file. A writer handed only this fixture could misattribute the third response. [Partial-batch defect #188](https://github.com/kmmbvnr/brainlint/issues/188)
