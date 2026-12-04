# Which reader should the author edit for?

At integrated main `452f75bc98d9107a8dc281d75256ecb58d637818`, the English event-loop
diagnostic correctly assigns “callback” to the novice and “a `fetch()` call” to the target
and expert. Its audience advice nevertheless tells the writer to explain a missing connection
to everyone. In Russian, the expert’s five-sentence RED001 diagnostic recommends a collapsible
note, but the mixed-audience summary says to shorten the passage. Following that summary
would remove material the primary reader needs. [Mixed-window defect #54](https://github.com/kmmbvnr/brainlint/issues/54) · [Shared-edit calibration #55](https://github.com/kmmbvnr/brainlint/issues/55)

## What the author sees

I ran each tutorial with its shipped configuration (model extraction plus illustrative
signals), then with the article recording alone (computed rules and post-pass). Both
paths used the same source, extraction and personas. The target JS developer already uses
fetch and wants to predict execution order. The Russian target uses dictionaries and wants
to understand when searches slow down. A warning can identify the right reader while
recommending an edit that would work against that reader’s goal.

| Input | Diagnostics | Advice rows | Counts, novice / target / expert |
|---|---:|---:|---|
| EN illustrative | 3 | 2 | 1 / 2 / 0 |
| EN computed | 14 | 9 | 9 / 9 / 5 |
| RU illustrative | 2 | 2 | 2 / 1 / 0 |
| RU computed | 12 | 9 | 9 / 6 / 1 |

Counts are per affected reader. Each final diagnostic contributes once to each named
reader; one sentence can have multiple diagnostics and just one advice row. In each of
these four runs and the three controls below I compared the CLI JSON with file and Markdown
stdin, the plain diagnostics, the explain timeline and advice, and the Python API. The
public `check_text` result matched CLI JSON after accounting for path. `--explain --format json`
also preserved JSON. Text and explain on stdin matched file output with the path replaced.

Every explain cell had `!` and exactly the listed rules when that reader had a final
diagnostic at the anchor. Each advice line reproduced the matrix row's text and position.
Plain output contained the same diagnostic messages and did not print the matrix. I
checked diagnostic starts and ends against the original Python string, and matrix spans
against the sentence spans in `analyze_text`. The matrix locates the anchor sentence
while a window diagnostic covers the whole passage. A reader can therefore follow the
same 9:1 link and see different span lengths in the two JSON structures.

## Decisions on actual edits

Ratings use [the writer’s rubric](../RUBRIC.md). The recorded-signal examples carry
human-written `metrics.notes`; computed diagnostics carry per-reader `metrics.evidence`.
An empty fixture note stays empty. The cases below distinguish problems with the finding
from problems introduced when summarizing it.

| Case | Diagnostic, evidence and timeline | Audience advice and writer verdict |
|---|---|---|
| EN computed s4, all readers, mixed evidence | At 9:1 the runtime “puts its callback into the task queue”. All three cells mark LOD003. The warning quotes “callback” for novice, “a `fetch()` call” for target and expert; JSON preserves the three entries. This reproduces the original #37 input with the attribution fixed. | “Rewrite this step for all readers. Explain the missing connection before proceeding.” **Right place, bad message** for novice, who would benefit from naming the work the callback performs. **False-positive** for target and expert: explaining fetch again slows down the scheduling example. The grouped evidence survives in the diagnostic but disappears from the recommended edit. |
| RU illustrative s4, novice only | «Хеш-функция превращает ключ в число, т. е. в номер корзины в массиве.» At 9:1 novice has `3/2! LOD001`, the others have no marker. The info message is fully Russian even with an empty note. | «Добавьте пояснение или короткий пример для читателей novice». **Useful**: show one key mapping to one slot. The primary reader can continue without a general introduction to arrays. |
| RU illustrative s10, novice and target | At 22:1 both cells mark LOD003; the warning preserves «“Разрешение коллизий” в тексте не объяснялось» in both readers’ notes. The frame and severity badge are Russian. Expert is unmarked. | «Определите новый термин для novice, target». **Useful** for both when read with the diagnostic: show how to find the intended key after two enter the same bucket. The earlier definition of a collision should stay. |
| RU computed s4, mixed difficulty and expert redundancy | Novice `3/2! LOD003`, target `2/3! LOD003`, expert `0/5! RED001`. Evidence distinguishes «ключ» and «корзины». The expert info diagnostic covers 9:1–17:75 and relates s5–8; only s4 carries its marker. | «Определите новый термин для novice, target. RED001: Сократите повтор для expert.» **Debatable** for novice, **useful** for target if the bucket is explained, **right place, bad message** for expert. Cutting five sentences would deprive target of the insertion, collision and analogy that explain lookup. The diagnostic’s collapsible note serves both goals. |
| RU computed s8, novice only | At 17:1 the analogy says «номерок сразу говорит, на каком крючке висит пальто». Novice gets LOD003 for «крючке». Only that cell carries `!`. | The same lower-bound advice as illustrative s4 is a **false-positive** here. A familiar coat hook already *is* the teaching example. Explaining it lengthens the analogy without explaining the table. |
| Additional recorded golden, RU migrations s2, expert only | The stock tutorials do not naturally have a standalone expert-only redundancy row. In `ru-08-cold-reference`, “Сама миграция — это файл с номером в имени…” starts a window at 4:1–8:60. Expert alone has RED001 and the info evidence links s3–6. Only s2 has its window marker. | «Сохраните объяснение для target. Предложите читателям expert сворачиваемую справку.» **Useful** for the database administrator. Keep the explanation of up/down migrations available to the primary reader. This is the positive control for the mixed row in #54. |

### Other tutorial rows

- **EN illustrative.** At s4 “Split the dense step for target” is a **false-positive** for
  a reader who knows asynchronous operations and callbacks. Defining callback for novice
  is **useful**. S9 MIS001 for target is **debatable**: the separate queue already corrects
  the belief, but a timer/promise ordering example would help.
- **EN computed.** S1 “thread” is already glossed for target (**false-positive**); novice's
  parallelism misconception is real, though quoting “JavaScript” gives a **right-place-bad-message**.
  At s2 rewriting the motivating question about responsiveness is a **false-positive** for all.
  At s5 defining “callback” for novice and “the call stack” for target is **useful**; the
  detailed diagnostic now identifies both terms. At s6 defining “This” for target/expert
  is a **false-positive**. The timer result surprises novice, but s7 explains it (**debatable**
  at s6). At s7 another timer-callback definition for target/expert and a misconception
  warning for novice are **false-positives**. S8’s “one cook” advice for novice and target
  would interrupt a useful analogy (**false-positive** for both). At s9 defining promise
  callbacks is **useful** for novice; repeating the queue distinction for target is
  **debatable**. At s10 rendering appears for the first time (**debatable** bridge for novice
  and target); a rewrite for the scheduling expert is a **false-positive**.
- **RU computed.** S1 detects novice's scan belief but quotes the table name
  (**right-place-bad-message**). S2 asks *how* the scan is avoided; adding the answer
  before that question is a **false-positive** for novice and target. Both already see the
  bucket mapping at s5–6, so another explanation there is a **false-positive** for both.
  At s7 splitting the one-clause collision definition for novice is a **false-positive**.
  At s9 defining familiar buckets for novice or inserting a motivating question for target
  is a **false-positive**: the sentence opens with the condition of buckets filling up.
  At s10 both novice’s missing-inference advice and target’s term advice are **right place,
  bad message**: the omitted operation is collision resolution, not fast lookup generally
  or «корзины». The illustrative note at the same anchor is more precise.

## Controls and reproduction

1. **Withdrawal.** Both computed s3s have no final finding, matrix row or marked cell.
   “The answer is the event loop” is explained at EN s5; «Ответ — хеш-функция» at RU s4.
   The analysis trace records these later sentence IDs for novice and target. Both silences
   are **useful**.
2. **Disabled rule.** Disabling LOD001 in the *illustrative* RU config removes s4 from the
   text, JSON diagnostics, counts, advice and explain markers. S10 remains. Counts become
   1 / 1 / 0. The public analysis trace still contains the fixture’s input signal at s4;
   `check_text` and all author-facing reports filter it. Treating that lower-level trace
   as the final report would miscount one finding.
3. **Custom primary.** In the migrations golden, I renamed novice/target/expert to
   operator/reviewer/dba and made **operator**, the first profile, primary. Same article,
   overlays and extraction. The RED001 remained info for dba, with the same original span.
   The header marks `operator*`; the advice now reads «Сохраните объяснение для operator.
   Предложите читателям dba сворачиваемую справку.» Counts in that order are 7 / 4 / 3.
   Keeping the explanation for the new primary is **useful**.

From the repo root at the revision above:

```sh
export BRAINLINT_OFFLINE=1
B() { uv run --offline --no-sync brainlint check "$@"; }
for pair in en/event-loop ru/hash-table; do
  lang=${pair%/*}
  name=${pair#*/}
  cfg=examples/$lang/brainlint.yaml
  article=examples/$pair.md
  for fixture in "examples/$lang/fixtures" "examples/$lang/fixtures/$name.json"; do
    B "$article" --config "$cfg" --fixtures "$fixture"
    B "$article" --config "$cfg" --fixtures "$fixture" --explain
    B "$article" --config "$cfg" --fixtures "$fixture" --format json
    B - --stdin-format md --config "$cfg" --fixtures "$fixture" --format json < "$article"
  done
done
```

To repeat the two edited configurations without changing tracked inputs, run the following.
The suite on this revision passed 184 tests offline. These are author judgments using the
configured profiles; neither run collected feedback from human readers.

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import yaml

def show(path, config):
    with TemporaryDirectory() as tmp:
        cfg = Path(tmp, "brainlint.yaml")
        cfg.write_text(yaml.safe_dump(config, allow_unicode=True))
        run = subprocess.run([".venv/bin/brainlint", "check", str(path), "--config", str(cfg), "--explain"])
        assert run.returncode == 1

ru = Path("examples/ru")
config = yaml.safe_load((ru / "brainlint.yaml").read_text())
config["llm"]["fixtures"] = str((ru / "fixtures").resolve())
config["rules"] = {"LOD001": {"enabled": False}}
show(ru / "hash-table.md", config)

source = Path("tests/golden/ru-08-cold-reference.md")
case = yaml.safe_load(source.with_suffix(".yaml").read_text())
config = {key: case[key] for key in ("concepts", "personas")}
recording = Path("tests/fixtures/golden") / (source.stem + ".json")
config.update(lang="ru", llm={"backend": "replay", "fixtures": str(recording.resolve())})
show(source, config)
for reader, name in zip(config["personas"], ["operator", "reviewer", "dba"], strict=True):
    reader.pop("audience", None)
    reader["id"] = name
config["personas"][0]["audience"] = "primary"
show(source, config)
PY
```
