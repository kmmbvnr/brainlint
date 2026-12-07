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

## `#405` / `#427` LunaDecider CI Archive Patch Provenance

In `#405` (PR `#413`, commit `2b1ae87`), adding the non-destructive `LOD003` Stage 3 fallback predicate `edit_consistent_with_text` changed the request hash ONLY for `LOD003` Stage 3 Decisions API calls (Stage 1, Stage 2, and all non-`LOD003` Stage 3 calls were untouched). Rather than re-recording the full Stage 1/2/3 pipeline (which would introduce `#412` run-to-run variance), the CI replay archives were **selectively patched**:

- `tests/fixtures/luna_gate/goldens.tar.gz`: `+52` patched `LOD003` Stage 3 entries
- `tests/fixtures/luna_gate/d9.tar.gz`: `+151` patched `LOD003` Stage 3 entries
- `tests/fixtures/luna_gate/en_cataphora_silence.json` & `en_lod003_and_expert_silence.json`: `+2` patched `LOD003` Stage 3 entries

Each patched entry replayed the exact existing Stage 3 `input` with the expanded `questions` list (`+edit_consistent_with_text`) and inserted the resulting keyed response while preserving all Stage 1 and Stage 2 recordings verbatim. `qa/baseline/quality.json` did not change. Follow-up validation (`#427`) is recorded in [`docs/research/lod003-edit-consistency/README.md`](../../docs/research/lod003-edit-consistency/README.md).

## `#425` RED001 Argument-Free `adds_no_information` Selective Patch

In `#425`, splitting `RED001` Stage 3 so `adds_no_information` receives `candidate_finding = {rule, quote}` only (without Stage 2 `reason`/`edit`) changed request keys solely for `RED001` Stage 3 Decisions API calls (`0` D9 candidates affected):

- `tests/fixtures/luna_gate/goldens.tar.gz`: `+22` patched `RED001` Stage 3 entries (`11` candidates × 2 split calls)
- `tests/fixtures/luna_gate/ru_ref001_and_red001.json`: `+2` patched `RED001` Stage 3 entries
- `tests/fixtures/luna_editorial/en_obs_closed.json` & `en_obs_open_definition.json`: `+4` patched `RED001` Stage 3 entries

Verified deterministic across `k = 2` live golden runs (`RED001` `6/12/2 → 5/13/2`, `ok` `283/19` unchanged, D9 unchanged). Full report: [`docs/research/red001-argument-free/README.md`](../../docs/research/red001-argument-free/README.md).
