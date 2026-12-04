# Reading brainlint in a terminal

For a tutorial writer, the **reader summary** is the quickest way to check what the article conveyed. On both shipped tutorials it names two source-backed ideas in ordinary language, then distinguishes modeled learning from prior knowledge. Use **explain** when deciding what to edit for a particular audience. Plain diagnostics remain useful for locating a warning by file and line.

## What the writer sees

| View | End-user verdict at 48 and 100 columns |
| --- | --- |
| Help and init | Help identifies the built-in reader, the default language and the standalone summary command. Narrow help splits the example flag across display lines. The interactive wizard asks one question at a time, switches to Russian after `ru`, and makes its defaults visible. Both widths accepted a custom Russian reader. [Default, cancellation and overwrite checks](first-run.md) |
| Plain check | Findings preserve file, line, column, severity and affected audiences. An absolute path can occupy two narrow lines before the finding begins. With several readers, source order makes it easy to edit from the top down, but it takes scanning to find the primary reader's warnings. |
| Explain | At 48 columns the sentence now precedes the reader rows. At 100 the aligned table keeps wrapped sentence text in its column. Each location has one advice entry per rule and severity. At English 22:1 the target reader’s MIS001 warning and the novice’s QUD001 info are both visible. The asterisk on `target*` identifies the primary in the timeline. |
| Reader summary | English cites promise callbacks at line 22 and timer order at 17. Russian cites redistributing pairs at 21 and retrieving a pair from the same bucket at 10. All four anchors support their claims. In each language the expert shows no modeled knowledge gain. The Russian summary distinguishes the novice’s initial sequential-search belief from the addressed misconception. A shared takeaway appears once, with the primary reader listed first. |
| JSON | Parsed all four article/profile combinations. The diagnostic objects were identical before and after the explain fix. `texts[].summary.reader_outcomes` exposes each reader, full lists and evidence even when terminal output says “1 more.” The machine output preserves precision; the standalone view is much easier to scan. |
| Clean input and errors | With a one-sentence recording for “Read the page.” plain check exited 0 silently. JSON had an empty diagnostics list. The summary reported no modeled gain and no open questions. Empty stdin also exited 0. A missing file named the path and exited 2. Offline without a recording reported the first missing sentence and exited 2. |

**A formatting fix does not settle the editorial judgment.** On English line 4, the warning asks even the expert to explain that a page can wait for the network, which the question already says. Keep the question. On Russian line 9, making familiar material skippable helps the expert while retaining the explanation for novice readers. At line 16 the novice overload message counts the act of naming a collision several ways. Splitting that definition would make it harder to follow. The default reader's “Still open” section reports unanswered *questions*. A dangling reference can still require an edit even when that section is empty. [Paired public-passage control](public-passages.md)

## Integrated checks

I used real 48×24 and 100×24 PTYs, in clean directories, with the API key unset and offline mode enabled. I checked both languages with the default reader and with each article's configuration. Controls held the recorded extraction constant across revisions. From the checkout, repeat these commands at both terminal widths (for Russian substitute `ru` and `hash-table`):

```sh
export BRAINLINT_OFFLINE=1
unset OPENAI_API_KEY
lang=en
article=event-loop
base="$PWD/examples/$lang"
brainlint --help
brainlint check --help
brainlint check "$base/$article.md" --lang "$lang" --backend replay --fixtures "$base/fixtures/$article.json"
brainlint check "$base/$article.md" --config "$base/brainlint.yaml" --fixtures "$base/fixtures/$article.json" --explain
brainlint check "$base/$article.md" --config "$base/brainlint.yaml" --fixtures "$base/fixtures/$article.json" --reader-summary
```

Repeat either article command with `--format json` for structured evidence. Run `brainlint init` in a fresh directory. Article runs exited 1 for findings in both text views and JSON.

| Change | Original failure, control and integrated result |
| --- | --- |
| #84 / #90 | Baseline `6f04b4a` had no reader-summary command. Initial PR head `c97d9cd` printed a 78-column layout on a 48-column terminal. On merged `25612e54427918fe4b5370e7da96c3e8dd907233`, all four summary variants fit 48 columns with indented continuations. At 100 columns their longest line was 78. Source locators and distinct groups survived. [#90 verdict](https://github.com/kmmbvnr/brainlint/issues/90#issuecomment-7413424652) |
| #89 | Before the fix the three-persona timeline used almost all 48 columns for its prefix. The advice repeated after the timeline. PR head `87b4469a54be1fd67b3ecd3ead3b131d599d0267` and integrated `1f6db4430a0b8afc6bc6cf366e59a1f0a70d2ae5` passed. The English three-reader explain took 118 lines at 48 columns and 60 at 100. The role-specific edits remained distinct, and the English single-reader line 22 recommendation appeared once. Plain/JSON retained 7/13 findings for English and 5/9 for Russian (single/three readers). [#89](https://github.com/kmmbvnr/brainlint/issues/89) |
| #93 | On the original public energy recording, three Introduced bullets had reproduced consecutive sentences from one paragraph. PR head `70f5d59effffc4dd5852545a2d81bd934f2a3698` and integrated `332ab05728adf3f793f57ae3a2159a5ad031a459` returned identical text and JSON on all three #87 recordings. At 48 columns the entire energy summary took 17 lines, with short line-5 labels for the law, energy and the mathematical principle. Python took 15 lines. All five energy and six Python learning entries retained full source sentences in JSON. The broken Python control still added only REF001. [#93](https://github.com/kmmbvnr/brainlint/issues/93) |

With three readers a narrow terminal still needs several screens for the full timeline. For the same English article, standalone summary took 38 lines at 48 columns. The focused reader-summary, divergence and CLI tests passed (41 tests on `1f6db44`).

On final main `332ab05`, both shipped articles and all profiles still fit the 48/100-column bounds in explain and summary. The full offline suite passed (222 tests). Related labels such as the Python keyword and its expansion can still feel repetitive. The original source evidence is available in JSON when the compact labels are insufficient.
