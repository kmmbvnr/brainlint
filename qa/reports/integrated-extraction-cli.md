# A writer’s review of extraction, replay and computed findings

Tested integrated main `e05b8d685a3f0deb87d4355af3081642b4f50cbd`, offline, for #30.
Both example CLI runs locate the correct original text and apply the primary-reader
severity correctly. The shipped examples display **five diagnostics selected by human-written
signals**. Selecting only the model extractions produces **25 computed diagnostics** on
the same words and reader profiles. A difference between these outputs does not measure
accuracy: the illustrative signals were written to demonstrate the interface.

The most consequential reporting error is visible in the English queue example. A novice needs
help with “callback”; the target already uses callbacks. The grouped message tells the author
to define it for both. The individual decisions still contain distinct evidence.
[Reporting defect #37](https://github.com/kmmbvnr/brainlint/issues/37)

## CLI checks

From the repository root, with dependencies installed:

```sh
export BRAINLINT_OFFLINE=1
B() { uv run --offline --no-sync brainlint check "$@"; }
for pair in en/event-loop ru/hash-table; do
  lang=${pair%/*}
  name=${pair#*/}
  cfg=examples/$lang/brainlint.yaml
  article=examples/$pair.md
  B "$article" --config "$cfg" --backend replay --explain
  B "$article" --config "$cfg" --format json
  B - --stdin-format md --config "$cfg" --format json < "$article"
  B "$article" --config "$cfg" --fixtures "examples/$lang/fixtures/$name.json" --format json
done
```

The fixture directory contains the article's `extract-v2` recording from `gpt-6-luna`
and a separate `signals.json`. With the directory, recorded signals select the diagnostics.
With the article JSON alone, the CLI runs #23's rules on the recorded extraction. Neither
path needs a key. Sentence IDs below are 1-based prose sentences, excluding headings and fences.

| Check | Observed result on main |
|---|---|
| File vs Markdown stdin | Both languages and both decision paths returned 1. Every diagnostic field other than the path matched, as did the complete text summary. Stdin diagnostics use `<stdin>`. |
| Location | For all 30 diagnostics across both modes the source slice `text[start:end]` matched a recorded sentence. Both endpoints agreed with 1-based line/column recomputed from the original Unicode text. Two sentences on one line remain distinct (RU s6 at 16:1, s7 at 16:43). |
| English default / Russian override | Removed `lang` from temporary copies of the two configs and made their fixture paths absolute. Omitting `--lang` gave `summary.lang=en`; `--lang ru` gave `ru`. |
| Severity | Set LOD001, LOD003 and MIS001 severity to `error` in those copies. Every illustrative diagnostic including target became error; novice-only findings remained info. Exit was 1 in both cases. Text badges are localized. |
| Missing stdin recording | `printf 'Unrecorded text.' \| B - --stdin-format md --config examples/en/brainlint.yaml` exited 2 with `brainlint: error: <stdin>: no recorded extraction for s1: 'Unrecorded text.'`. Same with the Russian config. |
| Empty stdin | The same commands with empty input and JSON output exited 0 with an empty diagnostics list. |
| Timeline and language | In illustrated RU, s4 novice has `3/2! LOD001`; s5 novice has `3/2` with no finding. The badge is Russian, but the recorded-signal message starts “Too many new or not-yet-integrated elements”. [Localization defect #38](https://github.com/kmmbvnr/brainlint/issues/38) |

To repeat the default-language and severity probe, keep the fixture location absolute when
moving the temporary config:

```sh
uv run --offline --no-sync python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import yaml

with TemporaryDirectory() as tmp:
    for lang, name in [("en", "event-loop"), ("ru", "hash-table")]:
        base = Path("examples", lang)
        config = yaml.safe_load((base / "brainlint.yaml").read_text())
        del config["lang"]
        config["llm"]["fixtures"] = str((base / "fixtures").resolve())
        config["rules"] = {rule: {"severity": "error"} for rule in ("LOD001", "LOD003", "MIS001")}
        path = Path(tmp, "config.yaml")
        path.write_text(yaml.safe_dump(config))
        args = [".venv/bin/brainlint", "check", str(base / (name + ".md")), "--config", str(path),
                "--format", "json"]
        if lang == "ru":
            args.extend(["--lang", "ru"])
        run = subprocess.run(args, capture_output=True, text=True)
        assert run.returncode == 1
        result = json.loads(run.stdout)
        assert result["texts"][0]["summary"]["lang"] == lang
        for d in result["diagnostics"]:
            assert d["severity"] == ("error" if "target" in d["metrics"]["personas"] else "info")
PY
```

## Read the extraction before scoring it

**English.** Novice has written small scripts; target already uses fetch and promises;
expert debugs scheduling. At s1 “i.e. one statement at a time” glosses *thread*, yet
the recording lists it only as used. The title motivates the topic, and s2 explicitly asks
how the page stays responsive. S3 “The answer is the event loop” names the mechanism.
Closing both recorded questions there loses the reason the reader needs s4–5 to *explain* it.
At s4 the extracted prerequisite “The runtime can put callbacks into a task queue” is
marked unstated even though that is the sentence’s main clause. Its mechanism role is
appropriate. At s6 “This prints \"now\" first” refers to the code immediately above.
Extraction maps “This” to page responsiveness instead. S7 gives the reader the reason
for the timer result, yet records only a contradiction. S8 correctly identifies the restaurant
as an analogy and s10 correctly identifies the recap.

**Russian.** Novice knows arrays and suspects dictionaries scan all the keys; target
uses dictionaries and wants to predict when lookups slow down; expert has built a hash
table. S2 «Как ей удаётся не перебирать все ключи?» opens a real question. The extraction
makes the premise of this question an unstated prerequisite; flagging the question
interrupts the motivation for s3–5. S4 introduces the hash function through its operation.
S7 correctly records a definition: two keys reached one bucket in s6, and «Это называется
коллизией» names that event. Its extracted references instead map «Это» to the hash table
and include «корзину», absent from s7. S8 correctly maps «крючке» to the bucket as an
*unnamed* analogy. The decider still recommends defining the hook. At s10, «Итак»
signals a recap; the recording says claim, maps «коллизий» to collision, and misses the
new *resolution* operation. Knowing what a collision is does not tell target how a lookup
finds the right key after one. [Reference calibration #39](https://github.com/kmmbvnr/brainlint/issues/39)

## Each illustrative finding as its affected readers

Ratings follow [the writer’s rubric](../RUBRIC.md). For a grouped finding, readers listed
together have the same verdict. The next table covers the separate computed run.

| Article / sentence / rule | Readers and verdict | Editorial consequence |
|---|---|---|
| EN s4 LOD003 | novice · right-place-bad-message | A fetch example helps, but I cannot tell what a callback does. Give one concrete callback and say when it runs. The message names the terms and offers no edit. |
| EN s4 LOD001 | target · false-positive | I already use callbacks and asynchronous operations. Only the task queue is new here. Splitting the known operation from its consequence obscures the mechanism. |
| EN s9 MIS001 | target · debatable | “Separate” directly corrects my one-queue belief. An example comparing a promise and timer would help me predict order; reiterating that there are two queues adds little. |
| RU s4 LOD001 | novice · right-place-bad-message | I know arrays but need to see how one key becomes a numbered slot. The English generic warning gives me neither the words nor an edit. |
| RU s10 LOD003 | novice, target · right-place-bad-message | The collision is defined; its resolution is not. The recorded note correctly identifies «разрешение коллизий». Show one lookup when two keys share a bucket. The mixed-language frame omits this action. |

## Each computed finding on the same passages

| Article / sentence / rule | Readers and verdict | What following the advice would do |
|---|---|---|
| EN s1 LOD003 | target · false-positive | The gloss after “i.e.” supplies the meaning needed for this example. |
| EN s1 MIS001 | novice · right-place-bad-message | Sequential execution challenges my parallel-JS belief, but “JavaScript” quotes the language name rather than the claim. Point to “one statement at a time”. |
| EN s2 LOD003 | novice, target, expert · false-positive | Staying responsive is the motivating everyday observation. Defining that phrase would delay the question. |
| EN s3 LOD003 | novice, target · debatable | This is just a name so far, but s4–5 immediately show its job. A standalone definition may duplicate the following demonstration. |
| EN s4 LOD003 | novice · useful; target, expert · false-positive | Defining callback helps novice. Both other readers know it; their individual winning quote is the fetch example. The grouped message loses that distinction. |
| EN s5 LOD003 | novice, target · right-place-bad-message | Novice still cannot follow the mechanism. Target needs the empty-call-stack condition explained, not a callback definition. The repeated novice word conceals target’s evidence. |
| EN s6 LOD003 | target, expert · false-positive | Both can identify “This” as the preceding timer example. Defining a pronoun breaks the example. |
| EN s6 MIS001 | novice · debatable | The result challenges my timer prediction, but the next sentence explains the wait. Worth keeping the result and reason adjacent. |
| EN s7 LOD003 | target, expert · false-positive | The timer callback is visible in the code and the sentence explains when it runs. A second definition would interrupt the explanation. |
| EN s7 MIS001 | novice · false-positive | This sentence resolves the expectation raised by the example. The recorded relation still says “contradicts”. |
| EN s8 LOD003 | target · false-positive | No definition of “one cook” is needed. The cook makes the one-thread model easier to picture. |
| EN s8 MIS001 | novice · false-positive | The analogy explains why two tasks cannot run simultaneously. Keep the analogy. |
| EN s9 LOD003 | novice · useful | “Promise callbacks” uses a term I do not know. A short example would let me follow the new scheduling order. |
| EN s9 MIS001 | target · debatable | The explanation explicitly says “separate”; demonstrate the ordering consequence if further help is needed. |
| EN s10 LOD002 | novice, target · debatable; expert · false-positive | Rendering appears for the first time. A link to what the user sees might help the first two readers. Expert can follow the recap; quoting “the loop” points away from the new step. |
| RU s1 MIS001 | novice · right-place-bad-message | Fast lookup raises a real doubt, but the noun «Хеш-таблица» alone does not conflict with my belief. The next question makes the issue explicit. |
| RU s2 LOD002 | novice, target · false-positive | The question invites exactly the explanation I need. Supplying the answer before asking it spoils that sequence. |
| RU s3 LOD003 | novice, target · false-positive | S4 immediately explains what the function does. Defining it twice adds work for both readers. |
| RU s4 LOD003 | novice · debatable; target · right-place-bad-message | Novice might need a concrete key. Target knows keys and needs the bucket explained; the merged message tells both to define «ключ». |
| RU s5 LOD003 | novice, target · false-positive | The pair was introduced in s1 and the numbered bucket in s4. Here we finally use them to store and retrieve a value. |
| RU s6 LOD003 | novice, target · false-positive | Two keys reaching the same bucket is the concrete example that leads to the definition in s7. Neither needs another definition of key here. |
| RU s7 LOD003 | novice, target · false-positive | The flagged sentence itself names the event just demonstrated. Repeating the definition would make the tutorial worse. |
| RU s8 LOD003 | novice, target · false-positive | A familiar coat hook illustrates the slot. Defining the hook mistakes the analogy for a technical term. |
| RU s9 LOD003 | novice, target · false-positive | Both already followed values into buckets. The new action is redistributing them as the array grows. |
| RU s10 LOD003 | novice, target · right-place-bad-message | Real gap, wrong term: «корзины» is familiar; collision resolution needs an example. The recorded signal in the previous table identifies the gap more accurately. |

## Computed baseline on the 20 model recordings

I scored each source named by a golden recording using the main-branch reader profiles and
the project's window/alternative matcher. All 20 produced computed decisions. The ten
additional cases from #8 had no recordings at this revision; the unfiltered runner stops at
`en-11-unknown-copy.json`. Their recording work is tracked in [#35](https://github.com/kmmbvnr/brainlint/issues/35).

| Rule | Hard hits | Hard misses | False positives | Soft disagreements |
|---|---:|---:|---:|---:|
| LOD001 | 0 | 3 | 2 | 1 |
| LOD002 | 2 | 1 | 8 | 1 |
| LOD003 | 0 | 0 | 115 | 0 |
| MEM001 | 0 | 4 | 0 | 0 |
| MIS001 | 2 | 2 | 20 | 0 |
| QUD001 | 4 | 0 | 10 | 0 |
| RED001 | 0 | 18 | 0 | 8 |
| Expected silence | 52 | 130 | — | 10 |

For example, `en-01` s1 says “A web scraper spends most of its time waiting for servers
to answer.” Extraction creates new IDs for “A web scraper” and “servers”; all three readers,
including the expert, get LOD003. A vocabulary missing a label does not establish that a
reader lacks that knowledge. Conversely, `en-03` s9 refers back to “the same key” after the
retry discussion. Novice and target get LOD003 rather than the expected reminder (MEM001).
These baseline counts include provisionally expected windows. Aggregation and late resolution
are tracked in [#31](https://github.com/kmmbvnr/brainlint/issues/31); their future output could
change the author’s verdict on s3 of either example. The figures above describe this revision only.

Reproduce the recorded subset on the tested revision:

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python - <<'PY'
from collections import Counter, defaultdict
import json
from pathlib import Path
import yaml
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import read_source
from tests.golden_runner import score

totals = defaultdict(Counter)
for fixture in sorted(Path("tests/fixtures/golden").glob("*.json")):
    recording = json.loads(fixture.read_text())
    source = Path(recording["source"])
    case = yaml.safe_load(source.with_suffix(".yaml").read_text())
    config = load_config(overrides={
        "lang": case["language"], "concepts": case["concepts"], "personas": case["personas"],
        "llm": {"backend": "replay", "fixtures": str(fixture)},
    })
    assert not recording.get("signals")
    result = lint(read_source(str(source)), config)
    assert [s.text for s in result.analysis.sentences] == [s["text"] for s in case["sentences"]]
    counts, _ = score(case, result)
    for rule, row in counts.items():
        totals[rule].update(row)
for rule, row in sorted(totals.items()):
    print(rule, dict(row))
PY
```
