# CLI parity: brainlint vs Airlint

Issue #14. Tester: QA, 2026-12-04.

- brainlint `67cde34` (main), `uv sync`, replay backend, `examples/en` and `examples/ru` configs.
- Airlint `0e82956` (main at `/Users/kmmbvnr/Workspace/Playground/11-airlint`, not modified),
  `--backend rules`, `AIRLINT_OFFLINE=1` so nothing was downloaded.
- Each check ran both tools with the same arguments. stdout, stderr and the exit code were captured
  separately. The two tools' rules differ by design, so the comparison is about the interface, not
  the findings.

Inputs were built in a scratch directory from `examples/en/event-loop.md`, so the brainlint replay
fixtures still match every sentence: the plain file, a UTF-8 BOM, CRLF line endings, BOM + CRLF,
YAML front matter, a fenced code block plus an HTML comment inserted after the first paragraph, an
empty file, a directory (`a.md`, `sub/b.md`, `.hidden/c.md`, `node_modules/d.md`, `notes.rst`), the
same text as `.txt`, stdin, a missing file and broken configs.

## Results

| Check | Airlint | brainlint | Verdict |
|---|---|---|---|
| `--help` (top) | subcommands `check`, `models` | `check` only | intended: no models to manage (D8) |
| `check --help` flags | `--format {text,json,html,svg}`, `--config`, `--lang`, `--mode`, `--parser`, `--stdin-format {text,md,rst}`, `--no-syntax`, `--backend {auto,rules,tts}`, `--explain` | `--format {text,json}`, `--config`, `--lang {en,ru}`, `--stdin-format {text,md}`, `--backend {openai,replay}`, `--fixtures`, `--explain` | intended: D8 lists exactly brainlint's set; speech-specific flags and formats stay in Airlint |
| `--version` | `airlint 0.2.0`, exit 0 | `brainlint 0.1.0.dev0`, exit 0 | same |
| Default language | `en` (`defaults.yaml`, help text) | `ru` | **bug #17**: D8/D19 say "default `ru`, like Airlint", but Airlint's default is `en`; a config without `lang:` runs English text as Russian with no warning |
| `--lang` over config `lang` | flag wins | flag wins (`summary.lang` = `ru` with an `en` config) | same |
| `--lang de` | exit 2, `airlint: error: unsupported language 'de' (available: en, ru)` | exit 2, argparse usage + `invalid choice: 'de' (choose from en, ru)` | same: exit 2 on stderr and valid values listed; only the wording differs |
| Text output line | `path:line:col: RULE message` | `path:line:col: RULE message` | same |
| Severity in text output | not shown | not shown | same (see message note 5) |
| JSON top level | `version` (str), `diagnostics`, `texts` | same keys and types | same |
| JSON diagnostic fields | `rule_id, severity, message, path, start, end, line, column, end_line, end_column, metrics` | same 11 fields, same types | same |
| JSON `metrics` | rule-specific | `personas` (list), `sentence`, `notes` | intended (D8: personas in `metrics.personas`) |
| JSON `texts[].summary` | speech timing, backends | `lang`, `backend`, `sentences`, `sections`, `personas` (ids, primary, counts, matrix) | intended (D8: divergence matrix in `summary.personas`) |
| Offsets, plain `.md` | code points, 1-based line/col | same | same: line/col recomputed from `start`/`end` agree for all diagnostics |
| BOM | removed before offsets | removed before offsets | same (`start` 227 with and without BOM) |
| CRLF | `\r` counted as a code point | `\r` counted as a code point | same (`start` 227 → 235 in both conventions; all 30 diagnostics across the six variants consistent) |
| YAML front matter | masked, offsets kept | masked, offsets kept; still 10 sentences | same |
| Fenced code block, HTML comment | masked | masked; still 10 sentences, nothing anchored inside | same |
| Inline code | dropped from the timeline sentence ("e.g. a call") | kept in the sentence ("e.g. a `fetch()` call") | intended: brainlint README "Inline code stays in the sentence", golden format (#4); D8's "skip inline code" should say so (PM) |
| Headings in `--explain` | listed as lines | not listed | intended (D18: headings are not sentences) |
| `--explain` placement | timeline on stdout, then findings | timeline on stdout, then findings | same |
| `--explain` header | `== path (duration backend: rules)` | `== path (lang: en, backend: replay)` | same shape; content intended |
| `--explain` body | breath groups with durations | `line`, one column per persona (`load/ceiling`, `!`, rule id), `*` on the primary | intended (D8) |
| Directory | recursive; `.hidden/` and `node_modules/` skipped; `.rst` read | recursive; same skips; `.rst` ignored | same skip list; `.rst` intended (D8: `.txt`/`.md`) |
| `.txt` | plain text (code fence read as prose) | plain text (heading is a sentence) | same |
| stdin `-` | path `<stdin>` in text and JSON | path `<stdin>` in text and JSON | same |
| stdin default format | text | text | same |
| stdin name in errors | n/a (no comparable error) | `brainlint: error: -: no recorded extraction …` | **bug #19**: diagnostics say `<stdin>`, errors say `-` |
| Empty file | exit 0, no output; JSON with an empty `diagnostics` | same | same |
| Missing file | exit 2, `airlint: error: nope.md: No such file or directory` on stderr | same text with `brainlint:` | same |
| Unknown config key | exit 2, `unknown key(s) in FILE: colour` | same | same |
| Unknown rule id | exit 2, `unknown rule id(s) in config: XYZ999` | same | same |
| Malformed YAML | exit 2, `FILE: invalid YAML: …` with the parser's location | same | same |
| Missing `--config` file | exit 2, `nope.yaml: No such file or directory` | same | same |
| No `PATH` / bad `--format` | argparse usage, exit 2 | same | same |
| `rules.ID.enabled: false` via `--config` | rule silenced | rule silenced (RED001) | same |
| `rules.ID.severity` via `--config` | applied to every diagnostic of the rule | applied only when the primary persona is affected; otherwise `info` | **bug #18**: the D17 behaviour is intended, but undocumented where severity is configured |
| Exit codes | 0 none / 1 findings / 2 error | same in every run above | same |
| No config at all | runs with defaults | exit 2: `no personas configured: add a 'personas:' list … (see examples/en/brainlint.yaml)` | intended: personas are required (D8 adds `personas:`); the message says what to do |
| `--backend openai` | n/a | exit 2: `the openai backend is not implemented yet (#5); use --backend replay …` | intended (#5) |
| Replay, sentence without a recording | n/a | exit 2: `FILE: no recorded extraction for s1: '…'` | intended (README) |

## Messages, read as a writer

The rules are not implemented yet, so the details after the colon come from hand-written replay
fixtures. The frame (rule text, persona list) is code and will reach users, so these notes are for
when the rules land. They are not bugs today.

1. **The rule description is repeated as the message.** "LOD001 Too many new or not-yet-integrated
   elements in one step for target: Task queue, asynchronous operation and callback in one step."
   The first half is the rule table's definition, the second half says the same thing again, and
   "not-yet-integrated elements" is jargon. D8's own example is shorter and more useful:
   "LOD001 Three new concepts at once for novice, target: …". Lead with the count and the concepts,
   then the fix ("introduce X first, or split").
2. **"for novice" attaches to the wrong words.** "Uses an unfamiliar term as if it were known for
   novice" reads as "known for novice". Put the persona first, or in brackets at the end:
   "LOD003 Novice has not met 'callback' or 'asynchronous operation'; define them before use."
3. **No suggested change.** None of the four English messages says what to change. Most
   Airlint messages end with an action ("Read the sequence aloud.", "Rewrite the passage before «говоря» as
   shorter sentences."). That is the third rubric question (`qa/RUBRIC.md`). Without it, a correct
   finding is rated `right-place-bad-message`.
4. **No quote of the problem text.** Airlint quotes the fragment («…», "…"), so a writer can find it
   without opening the file. brainlint gives only `line:col` of the sentence start. Quote the
   concept or the start of the sentence, especially when two sentences share a line (`17:1`,
   `17:26` in the example).
5. **Severity is invisible in text output.** This is the same in Airlint, so it is not a parity bug.
   But in brainlint it hides the most important distinction D17 makes: is this a problem for my main
   reader, or info about someone else? "RED001 Adds nothing new for expert" looks as urgent as the
   primary persona's MIS001. Consider naming the primary persona with `*`, as `--explain` does, or
   ordering primary findings first.
6. **Mixed languages on Russian texts.** "LOD003 Uses an unfamiliar term as if it were known for
   novice, target: «Разрешение коллизий» в тексте не объяснялось." The frame is English and the
   detail Russian (from the fixture). Airlint's messages are English and quote the Russian text. Pick
   one convention for brainlint's generated details before #5 records real fixtures.
7. **`RED001 Adds nothing new for expert`** fires per sentence on "In short, the loop runs one
   task, then all microtasks, then renders." That sentence is a recap at the end of a section. Under
   D16/D23, RED001 for an expert is window-level (≥ 5 sentences), and a recap never gets
   per-sentence RED001. The signal comes from the hand-written fixture, so this is a note for the
   fixture and for the rule implementation. A writer following it would cut the summary that the
   novice needs.
8. **`--explain` shows `!` without a finding.** Novice rows `10:1 4/2!`, `22:1 3/2!` and `23:1 3/2!`
   are over the load ceiling, but nothing is reported. A writer reads `!` as "problem here" and finds
   no message. Either explain why it was suppressed (for example, `4/2! (example follows)`) or reserve
   `!` for rows with a finding.

## How to reproduce

Run from the brainlint checkout; `A` is Airlint, `B` is brainlint:

```sh
export AIRLINT_OFFLINE=1
A() { uv run -q --project ../11-airlint airlint "$@"; }    # adjust the path to Airlint
B() { uv run -q brainlint "$@"; }
B check examples/en/event-loop.md --config examples/en/brainlint.yaml --format json
A check examples/en/event-loop.md --lang en --backend rules --format json
B check examples/en/event-loop.md --config examples/en/brainlint.yaml --explain
A check examples/en/event-loop.md --lang en --backend rules --explain
```

For the BOM and CRLF variants, prepend `\xef\xbb\xbf` or replace `\n` with `\r\n` in a copy of the
example. Then check that line and column recomputed from `start`/`end` on the original bytes (BOM
removed, `\r` counted) match the reported `line`, `column`, `end_line` and `end_column`. All 30
diagnostics across the six variants matched in both tools.
