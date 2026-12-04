# Editing after the post-pass

On integrated main `c7cbd53ffcfdc1a1baa137f33ffbff3c8c37d04b`, the author can keep
“The answer is the event loop” and «Ответ — хеш-функция» without inserting a second
definition. In both examples the post-pass correctly found the explanation in the text
that followed. It also exposed new bad advice: on the Russian definition “Это называется
коллизией”, removing the undefined-term candidate promoted an overload warning that would
break up a one-clause definition.

## How the comparison works

I ran the two examples and 30 golden recordings offline. Each run used the recorded
extraction alone. For each reader, I compared the first entry in `decision.candidates`
(the raw priority winner) to `decision.signals` after finalization. I also inspected
`decision.withdrawn` for lower-priority candidates: a correct withdrawal can leave the
displayed message unchanged. A backward link there records deduplication against an
earlier warning; it does not prove the article has supplied a definition.

Judgments below use [the writer's rubric](../RUBRIC.md). A useful withdrawal means the
reader benefits from the resulting silence. Sentence IDs count prose, including two
sentences on one source line. The goldens specify intended behavior; the recorded
extractions may misidentify terms or omit evidence. Synthetic controls below hold that
evidence fixed and do not measure extraction accuracy.

## Tutorial findings that changed

| Passage and readers | Raw → final | Author verdict and edit |
|---|---|---|
| EN s3, novice and target | LOD003 → silent, evidence s5 | **Useful withdrawal.** “The answer is the event loop.” S4 introduces the queue and s5 says when the loop takes the next callback. Keep the question and answer together. |
| RU s3, novice and target | LOD003 → silent, evidence s4 | **Useful withdrawal.** «Ответ — хеш-функция». The very next sentence explains how the key becomes a bucket number. A second definition would interrupt this sequence. |
| RU s4–8, expert | No raw redundancy → window RED001 | **Useful.** These five sentences cover familiar buckets and collisions. The collapsible-note advice preserves the coat-check analogy for novice and target. Info spans 9:1–17:75 and links s5–s8, including both sentences at line 16. |
| RU s5, novice and target | LOD003 deduplicated against s4 → LOD002 | **False-positive** for both. «Таблица кладёт пару в корзину с этим номером и потом ищет её там же» already supplies the very connection the warning requests. |
| RU s7, novice / target | LOD003 deduplicated against s6 → LOD001 / silent | **False-positive** for novice; **useful withdrawal** for target. The novice message counts «коллизией», «Это» and the entire sentence as separate material. S6 showed two keys reaching one bucket. Naming the event is the smallest sensible next step. The recording includes a reference surface absent from s7. [Extraction follow-up #39](https://github.com/kmmbvnr/brainlint/issues/39) |
| RU s8, target | LOD003 → silent via s7 | **Useful silence.** Target knows what a coat hook is. Novice still gets «крючке» as an undefined term, a **false-positive**; retain the analogy for the novice. |
| RU s9, target | LOD003 deduplicated against s8 → QUD001 | **False-positive.** «Когда корзины заполняются» gives the reason for growing the array in the same sentence. Asking a separate question first would repeat the condition. |
| RU s10, novice | LOD003 deduplicated against s9 → LOD002 | **Right place, bad message.** The recap needs the step that finds the right key after a collision. Asking the author to explain that “these mechanisms provide fast lookup” restates the conclusion. Target still gets LOD003 about buckets, also the wrong edit. |

On the unchanged English s2 the message asks **all three readers** to define “a page stay
responsive”. This is a **false-positive** on a motivating question. Model extraction turned an
ordinary phrase into a new concept. Forward resolution successfully fixes s3 while this s2
warning survives. See the [earlier same-input evaluation](integrated-extraction-cli.md) for
the other raw English and Russian findings.

## Golden passages and author controls

| Input | Observation | Verdict |
|---|---|---|
| `en-13-retention`, `ru-13-retention` | At s2 LOD003 survives for novice and target on “retention horizon” / «маркер согласованности». Neither later file-selection instruction defines the check. No s2 warning for expert. | **Useful** for both readers in EN; **right place, bad message** in RU because «восстановлением / маркер согласованности» also asks for a familiar operation to be defined. Explain how to read the marker. The novice s3 warning about “file name” / «файл» is a **false-positive** in both. |
| `en-14-file-location`, `ru-14-file-location` | At section end QUD002 is added for all three readers at s1, related to s6. English runs 3:1–3:50, Russian 3:1–3:47. The ending confirms completion without giving a directory. | **Useful** in both languages: provide the installation’s destination. EN s4–6 also deduplicate repeated LOD003 candidates for several readers; **useful silence** for familiar file operations. The surviving EN s1 “restored / file” for all and RU «возвращает» for novice are **false-positives** and split attention from the real question. |
| `en-15-open-stack` | At s4 the four pending questions produce one QUD003 for all three readers at 6:1–6:35, related to s1. All four questions receive answers before section end, so no QUD002. The raw s4 LOD003 disappears. | **Useful**: answer “Which folder receives restored files here?” before asking who receives the email. The new novice LOD001 at s5 is a **false-positive**: “The destination is a folder named Recovered” reduces the reader's load. Subsequent deduplication avoids repeating definitions of familiar terms. |
| `ru-15-closed-stack` | Four questions are answered in turn. No QUD003 or QUD002 for any reader. LOD003 withdrawals at s2, s5 and s8 further reduce noise. S3 still says «эту папку» has no referent for any reader. | **Useful silence** for the stack and the deduplicated ordinary terms. **False-positive** for REF001. S2 explicitly named «папку “Возвращённые”»; the extraction gave the name the ID for restoration, then introduced a fresh folder ID at s3. The analogous EN s2 “that folder” follows the question about the destination folder. Preserve both references. [Antecedent research #39](https://github.com/kmmbvnr/brainlint/issues/39) |
| `en-11-unknown-copy`, `ru-11-known-copy` | “Look for the badge we mentioned earlier” produces REF001 at s2 for all three. «Откройте эту карточку» produces no REF001 at s3; s1 introduced that card. | **Useful** warning and control. By comparison EN caching s5 calls “this morning's forecast” dangling for every reader, a **false-positive**: “this morning” tells us when the forecast was issued. [Defect #48](https://github.com/kmmbvnr/brainlint/issues/48) |
| `en-05-reverse-cohesion`, `ru-09-reverse-cohesion` | The English DBA gets no expected RED001 window: QUD001 on the email lookup and LOD003 on the book analogy interrupt the five low-load steps. Russian gets one expert note spanning s1–5 (3:1–7:73, related s2–5); s6 is outside it. | EN **missed**; the two interrupting messages are **false-positives** for this DBA. RU **useful**; make the familiar DNS introduction skippable without deleting the phone-book analogy. The RU novice’s promoted s3 LOD001 is **false-positive**: learning that a name needs an address is one bridge. Silence replacing the repeated LOD003 at RU s2/s5 for novice and target and s3 for target is useful. |
| `en-07-example-after-dense` | Novice s1 has a lower-priority LOD001. With only s1–2, the example makes a counter but never calls it after the outer function returns; LOD001 is retained below MIS001. With the full recorded s3 (calls return 1, 2, 3), LOD001 is withdrawn citing s2 **and** s3. MIS001 remains visible. | **Useful withdrawal**, and retaining the partial-coverage candidate is justified. The final MIS001 is a **false-positive** in the full passage: the count continuing after return is precisely the demonstration the novice needs. Splitting or cutting it would make the tutorial worse. |
| `en-10-question-heading` | The four-sentence merge explanation gets no QUD002 and no QUD001 on the opening mechanism. Appending the neutral fifth sentence “You can see both parents in the log.” creates QUD002 for all readers on the first prose sentence, related to s5. | **False-positive** in the extension. S3 already explains that diverged histories are joined with a two-parent commit. A correct prose anchor cannot rescue the wrong verdict. Keep the five-sentence minimum and the genuinely unanswered file-location control. [Defect and exact reproduction #47](https://github.com/kmmbvnr/brainlint/issues/47) |

**Mentioning versus explaining.** In a separate hand-specified extraction control, “For
example, copy the key into your notes” retained overload. Changing only the example to
“copy the key and port into your notes” withdrew it, just as a worked example identifying
order 42 and port 443 did. Only the latter explains what both terms do. The middle
withdrawal is a **missed** warning. The real closure example above shows why withdrawing
overload after full coverage matters. [Exact inputs and calibration proposal #49](https://github.com/kmmbvnr/brainlint/issues/49)

## Repeat the checks

At the revision above, both tutorials used their individual recording files. Pointing at
the entire examples fixture directory also loads illustrative signals. The following runs
exercise the computed decision path:

```sh
export BRAINLINT_OFFLINE=1
for pair in en/event-loop ru/hash-table; do
  lang=${pair%/*}
  name=${pair#*/}
  uv run --offline --no-sync brainlint check "examples/$pair.md" \
    --config "examples/$lang/brainlint.yaml" --fixtures "examples/$lang/fixtures/$name.json" --format json
done
uv run --offline --no-sync python -m tests.golden_runner
uv run --offline --no-sync pytest -q tests/test_postpass.py
```

Both CLI checks exit 1 with findings. The 30-case runner reported six hard hits for QUD002
and three for QUD003, with zero false positives for either in those unmodified cases.
REF001 had three hard hits and eight false positives. RED001 had one hard hit and 17
hard misses. Seven focused post-pass tests and all 176 suite tests passed. The heading
extension and mention-only control are outside those baseline counts.

To inspect raw/final winners, withdrawals and original spans from the same inputs, run
this from the repository root. For the partial closure control, use the original gold
profile and replay only the first two recorded sentences; the script checks both lengths.

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python - <<'PY'
from pathlib import Path
import json, yaml
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import make_source, read_source

for fixture in sorted([*Path("examples").glob("*/fixtures/*.json"),
                       *Path("tests/fixtures/golden").glob("*.json")]):
    record = json.loads(fixture.read_text())
    if not record.get("extractions") or record.get("signals"):
        continue
    path = Path(record["source"])
    if path.parts[0] == "examples":
        config = load_config(str(path.parent / "brainlint.yaml"),
                             overrides={"llm": {"fixtures": str(fixture.resolve())}})
    else:
        case = yaml.safe_load(path.with_suffix(".yaml").read_text())
        config = load_config(overrides={"lang": case["language"], "concepts": case["concepts"],
            "personas": case["personas"], "llm": {"backend": "replay", "fixtures": str(fixture)}})
    sources = [read_source(str(path))]
    if path.stem == "en-07-example-after-dense":
        partial = "\n".join(path.read_text().splitlines()[:-1])
        sources.append(make_source("partial-closure.md", partial, "markdown"))
    for source in sources:
        result = lint(source, config)
        sentences = {s.id: s for s in result.analysis.sentences}
        if path.stem == "en-07-example-after-dense":
            novice = result.analysis.steps[0].personas[0].decision
            assert "LOD001" in [s.rule_id for s in novice.candidates]
            if len(sentences) == 2:
                assert "LOD001" in novice.also and "LOD001" not in novice.withdrawn
            else:
                assert novice.withdrawn["LOD001"] == ["s2", "s3"]
        for step in result.analysis.steps:
            for reader in step.personas:
                d = reader.decision
                before = [s.rule_id for s in d.candidates[:1]]
                after = [s.rule_id for s in d.signals]
                if before != after or d.withdrawn:
                    print(source.path, step.sentence.id, reader.persona_id, before, after, d.withdrawn)
        for diag in result.diagnostics:
            anchor = sentences[diag.metrics["sentence"]]
            related = diag.metrics.get("related", [])
            assert set(related) <= sentences.keys()
            assert diag.start == anchor.span[0] and diag.end >= anchor.span[1]
            for offset, line, column in [(diag.start, diag.line, diag.column),
                                         (diag.end, diag.end_line, diag.end_column)]:
                assert line == 1 + source.text.count("\n", 0, offset)
                assert column == offset - source.text.rfind("\n", 0, offset)
            print(source.path, diag.metrics["sentence"], diag.rule_id, related, diag.message)
PY
```
