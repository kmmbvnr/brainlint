# RST input and expanded reader evidence

**Both operations passed on integrated main `0977a1ed819f981a9a44b55b25476aad543f23bc`.** The RST reader preserved warning locations through markup. The combined reader-summary and explain flags exposed the complete recorded evidence at 48 columns. Different extraction recordings gave different evidence for the same article.

## RST input

Local discovery, `read_source` and `split_source` covered all 56 Viewflow documentation RST files: 346 named headings, 1,342 prose sentences and 206 example blocks. The files contained 205 code-block directives and 106 autoclass directives. In `fsm/index.rst` the first three sentence spans were [317,391), [392,471) and [472,538), on lines 12, 12 and 14. The documentation stayed local. This was a parser smoke check, not a model evaluation of 1,342 sentences.

An original guide put an emphasized question inside a note after an autodoc directive, hidden navigation and a code example. It also included a two-cell list-table and an inline cross-reference in a seealso. Only the question, both cell texts, visible link label with inline literal, and closing paragraph became sentences. Neither the navigation target nor the example's printed string entered the prose stream.

Using `brainlint check guide.rst --backend replay --fixtures fixture.json --format json`, the English question “Where is the spare key?” received QUD002 at 19:5, raw span [191,214). Russian “Где лежит запасной ключ?” received QUD002 at 19:5, [191,215). Each span sliced to the exact question, excluding the emphasis markers. Recursive mixed-directory input and `brainlint check - --stdin-format rst` reproduced both spans. File input retained the file path and stdin reported `<stdin>`. Explain and both summary modes displayed the question.

## Expanded evidence

I ran the owner's Seedkit command in a 48-column PTY from a directory without a config, with `BRAINLINT_OFFLINE=1` and the API key unset:

```sh
brainlint check "$article" --reader-summary --explain
brainlint check "$article" --reader-summary
brainlint check "$article" --explain
brainlint check "$article" --format json
```

| Revision and response set | Compact / expanded lines | Expanded gaps / repairs / questions |
| --- | ---: | ---: |
| Parent `7a6bd08`, original v2 | 70 / 70 | Only the first three gaps and three questions appeared |
| #139 head `79a593257844c91bf7d06ab2b577f86251198fd4`, original v2 | 72 / 721 | 17 / 0 / 5 |
| Integrated `0977a1e`, original v2 | 72 / 721 | 17 / 0 / 5 |
| Same integrated build, complete v3 | 86 / 540 | 9 / 0 / 4 |

Every expanded gap premise, complete source sentence, question and line agreed with JSON in order after removing terminal wrap whitespace. The longest v3 gap source was 225 characters. Other evidence sections matched their JSON counts, including all 29 learning entries in both recordings. Compact output showed the expansion hint. Expanded output had no hidden counts, fit 48 columns and labeled incidental evidence. With v2 held constant, expanded text matched the reviewed head byte-for-byte on final main. Standalone explain matched the pre-feature output. JSON was identical with and without the view flags on each build.

Independent English and Russian replays supplied four routing gaps with a later repair for a new reader. Another reader knew the fourth route. Their first three gaps agreed; their lists correctly separated at the fourth. All five versus four gap/repair entries and all four open questions appeared in the corresponding groups. The complete 320-character English and 275-character Russian sentences survived wrapping. The focused RST and reader-summary suite passed (23 tests).

## Why a cache miss occurred

The owner's cache acquired new v3 responses during the live-directory check. On frozen copies, a complete v2-only run and a complete v3-only run each used 47 hits and zero calls. Adding only the *first* v3 response to complete v2 reproduced a miss at s2 for Python hash seeds 0, 1 and 123. The system prompt stayed identical; the first response changed a concept ID and an open question in the next user message. The current-schema s2 key prefix changed from `775c962d9d27` to `3a81a1f4d784`. This explains how partial recordings can become incompatible mid-run. Freezing the response set removed the run-to-run variation. Reproduction and recovery expectation are in [#145](https://github.com/kmmbvnr/brainlint/issues/145).
