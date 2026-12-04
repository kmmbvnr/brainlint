# Optional Decisions as an editing aid

## RED002 on integrated main 7656b3a

Tested `7656b3a9c4df444c2a4e70a219c7957aaf20a0e5` offline. I paired the English
panel-colour and Russian preview-aside passages with the first individual-reader responses
from #24 and their matched extraction records. The probabilities below come from the model
recording. Python applies the threshold, per-reader rule priority, grouping and reporting.

| Sentence and editing goal | Recorded probability (novice / target / expert) | Writer verdict at 0.5 |
|---|---|---|
| “Administrators can change the panel header to match company colours.” Recovering readers need their file; the administrator maintains the panel. | 0.88 / 0.89 / 0.42 | **Useful** for novice and target. Move branding to a maintenance note so the next instruction is “Select the missing file and click Restore.” Keep the detail accessible to expert. |
| «Кстати, в окне просмотра можно проверить содержимое файла до восстановления.» The reader must recover the correct version. | 0.01 / 0.00 / 0.00 | **Useful silence** for all three. Moving the preview aside would hide the check that prevents an incorrect restore. |

- **Default.** No RED002 findings, no Decisions usage object. Other rules still produce findings.
- **Isolated opt-in.** The English CLI exits 1. One warning at 4:1 quotes the original sentence;
  novice and target each have their own goal in JSON evidence and text. Explain marks only
  those readers and advises moving the aside. Russian exits 0 with no diagnostics, markers or advice.
  Both summary records show nine replayed answers, zero calls, zero charged tokens and zero estimated dollars.
- **Normal priority.** With the other rules enabled, both English RED002 decisions appear
  under LOD003 in `metrics.also`. Expert has no hidden RED002. The visible advice to define
  “Administrators” is a **false-positive**: the primary reader can identify who changes the
  colours; the problem is that this does not help restore the file. In Russian, LOD003 on
  «восстановления» for novice is also a **false-positive**, independent of RED002.
- **Threshold and errors.** At 0.9 the isolated runs both exit 0: same recordings, two lost
  English positives. Changing the novice goal to “Find my own document.” gives exit 2 on both
  articles with `no recorded RED002 decision for s1, novice`; no fallback to a paid request.
- **Actual recorded refusal.** In `annotated-goals.jsonl`, English Airlint/Terra line 27
  starts “`docs/marketing/` contains outreach and marketing drafts”. Its first RED002
  response has type `refusal`; the runtime probability parser returns `None`. This leaves a
  **missed** off-goal passage for a reviewer. A refusal is an abstention, not a zero observed
  probability. This external recording has a different request shape from the golden CLI
  replay. I checked it at the parser and separately ran the integration test that injects
  refusals into matched golden replay responses.

The six external marked passages gave 1/2 English and 3/4 Russian positives at 0.5, zero
of six at 0.9. They contain no negative examples. The expanded holdout has no RED002
positives, so these counts establish neither external precision nor held-out recall.

### Repeat the RED002 checks

In the project environment, set `BRAINLINT_OFFLINE=1`. The helper below constructs
temporary configs from the stored research requests. It uses no API key.

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, yaml
from tests.test_goal_predicate import goal_case

for case in ("en-12-panel-colour", "ru-12-helpful-aside"):
    for mode in ("default", "isolated", "priority", "strict", "missing"):
        with TemporaryDirectory() as tmp:
            source, cfg = goal_case(Path(tmp), case, isolated=mode != "priority",
                                    threshold=0.9 if mode == "strict" else 0.5)
            settings = yaml.safe_load(cfg.read_text())
            if mode == "default":
                settings.pop("rules")
            if mode == "missing":
                settings["personas"][0]["goal"] = "Find my own document."
            cfg.write_text(yaml.safe_dump(settings))
            cmd = [".venv/bin/brainlint", "check", str(source), "--config", str(cfg)]
            for args in (["--format", "json"], ["--explain"], []):
                print(case, mode, subprocess.run(cmd + args).returncode)
PY
BRAINLINT_OFFLINE=1 uv run --offline --no-sync pytest -q tests/test_goal_predicate.py
```

## Independent regression checks

- **#47, PASS.** PR #61 head `26aeb1d`, integrated main `7656b3a`. I replayed the
  original four-sentence Git passage and its neutral five-sentence extension. Neither
  reported the answered heading. The English and Russian file-location controls still
  emitted QUD002 for all three readers at s1, related to s6.
  [Original command and QA verdict](https://github.com/kmmbvnr/brainlint/issues/47#issuecomment-7411083765)
- **#48, PASS.** PR #63 head `7288853`, integrated main `27a4415`. On en-04 s5
  “this morning's forecast” no longer emits REF001 for any reader. On en-11 s2 the missing badge
  still emits REF001 at 4:1 for novice, target and expert. Same original goldens and
  extraction-only trace command as #44. [QA verdict](https://github.com/kmmbvnr/brainlint/issues/48#issuecomment-7411112369)
- **#54, PASS.** PR #71 head `5c25fb5`, integrated main `693b35b`. On RU hash-table
  s4 the summary keeps the explanation for target, offers expert a collapsible note, and
  retains the LOD003 action for novice/target. The pure expert migrations window still
  recommends a collapsible note. The shared per-sentence filler test still allows shortening.
  [Original CLI command and QA verdict](https://github.com/kmmbvnr/brainlint/issues/54#issuecomment-7411216599)

## Mixed mode on integrated main 8bd9a23

Tested `8bd9a23291d9bd88e882c77b07c635c17c639cf3`. Enabling shared LOD003 (0.90),
per-reader RED001 (0.50), shared confirmation of code MIS001 candidates (0.99), and
RED002 (0.50) changed the winning per-sentence decision in 188 of 432 reader-sentence
pairs. The biggest improvement was silence on passages the reader could already follow.
The main cost to the writer was losing real warnings or receiving a different, equally
unhelpful edit when a higher-priority rule stopped firing.

| Rule | Code hits / misses / false positives | Mixed hits / misses / false positives |
|---|---:|---:|
| LOD003 | 4 / 0 / 131 | 2 / 2 / 4 |
| RED001 | 1 / 17 / 0 | 1 / 17 / 1 |
| MIS001 | 2 / 2 / 20 | 1 / 3 / 0 |
| RED002 | 0 / 2 / 0 | 1 / 1 / 23 |
| LOD001 | 0 / 3 / 6 | 0 / 3 / 25 |
| LOD002 | 2 / 1 / 13 | 3 / 0 / 39 |
| Expected silence | 135 / 167 / — | 210 / 92 / — |

Counts use the checked-in matcher across all 30 cases, including fit cases. QUD002
(6 hits) and QUD003 (3 hits) maintained their results. LOD003 → silence accounted for
93 of the changed winners and LOD003 → LOD002 for another 30. The 20-case research
holdout had zero hard LOD003 positives. The expanded holdout adds two English positives;
there are no held-out RED002 positives. Several cases reuse topics and reader profiles.

### What changed for an author

| Actual passage | Code → mixed, reader verdict |
|---|---|
| EN retention s2, “Check the retention horizon before selecting a date.” | Both readers originally got LOD003. Mixed keeps the correct term and advice for novice (**useful**), but drops it for target (**missed**). Knowing how to restore files by date does not explain the cutoff. |
| RU retention s2, «Перед восстановлением сверьте маркер согласованности.» | Only novice still gets LOD003. The message quotes «восстановлением»; the action depends on «маркер согласованности». **Right place, bad message** for novice, **missed** for target. A per-sentence probability supplies no evidence for which of these two expressions to define. |
| EN scraper s1, “A web scraper spends most of its time waiting for servers to answer.” | Code flagged undefined terminology. Mixed tells novice “Cut the redundant sentence” and tells target to move it off-goal. Both are **false-positives**: the wait explains why concurrency is worth learning. Cutting it makes the next dense step worse. [Calibration case and filler control #73](https://github.com/kmmbvnr/brainlint/issues/73) |
| RU logging s5, «Таким образом, можно с уверенностью сказать, что логирование — это важно.» | Expert gets RED002 advice to put the conclusion in a note. **Right place, bad message**: it repeats the introduction; putting it in another location still gives the reader nothing new. The result does not demonstrate a gain in redundancy detection. |
| RU transaction s3, «Повторите тот же `SELECT` в первой транзакции: он вернёт уже уменьшенный баланс.» | Code flags target's belief in a snapshot fixed at BEGIN. Mixed emits no finding here (**missed**). A sentence about a fresh snapshot per query would resolve the contradiction. The English const-settings s2 is a positive control: novice still gets MIS001, anchored at the assignment, while other readers do not. |
| EN branding s2 | With the expanded recordings mixed mode displays the goal warning for **target only**. Novice gets LOD001 instead; expert is quiet. The author's useful edit is still to move branding out of the restore procedure. The recovery steps at s1 and s3 are quiet for everyone, correcting the default three-reader LOD003 warnings on them. |
| RU preview s2 | Mixed leaves RED002 silent for everyone and the entire row quiet for target and expert. Novice still gets LOD001 (**false-positive**): preview is the one extra action that verifies the version. The RED002-only control above is quiet for the entire passage. |

### Replay, output and accounting

The cross-case comparator transfers first-repetition probabilities from the expanded #24
archive by case, ordinal and reader layout. Today's code computes state, thresholds,
priority, windows, source quotes and messages. **These scores are historical observations.**
Rebuilding the deterministic request keys and replaying them through today's CLI checks
the software path. It does not establish how the model would respond to a fresh request,
supply a rationale for a highlighted word, or validate advice with human readers.

I separately replayed the 30 matched configs through CLI JSON, text, explain and
`check_text`. Text included the JSON diagnostic messages, explain reproduced the text
diagnostics and matrix advice, and the API agreed on rule IDs and evidence. At EN branding
s2 the RED002 warning belongs to target alone and quotes that reader's goal; the novice
overload remains a separate diagnostic. The Russian preview shows no goal marker. Both
three-sentence runs report 12 replays (one shared plus three individual batches per sentence),
zero actual requests, zero charged tokens and zero cost. Changing the novice goal without
changing the stored replies exits 2: `no recorded shared decision for s1`. No partial
JSON is written to stdout. Across the comparison, 576 archived requests represent an
estimated **$0.140841 historical cost**. This QA run spent $0.

To repeat the score and endpoint checks at the mixed-mode revision:

```sh
export BRAINLINT_OFFLINE=1
uv run --offline --no-sync python -m scripts.compare_joint
uv run --offline --no-sync pytest -q tests/test_optional_decisions.py tests/test_goal_predicate.py
```

To inspect a specific author-facing disagreement through the normal CLI, run this from the
repo root. Change the case ID to any row above. It builds disposable goal-response and
extraction fixtures and runs both modes against the same Markdown.

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python - <<'PY'
import json, shutil, subprocess, yaml
from pathlib import Path
from tempfile import TemporaryDirectory
from brainlint.goals import request_key
from scripts.compare_joint import METHODS
from scripts.record_decisions import requests, read_records
from tests.test_golden_fixtures import FIXTURES, GOLDEN

case_id = "ru-13-retention"
case = yaml.safe_load((GOLDEN / (case_id + ".yaml")).read_text())
observations = {tuple(r["key"][:3]): r["response"] for r in read_records(expanded=True)
                if r["key"][0] == case_id and r["key"][3] == 1}
with TemporaryDirectory() as tmp:
    fixtures = Path(tmp, "replay")
    fixtures.mkdir()
    saved = {}
    for idx, body in requests(case, expanded=True):
        payload = json.loads(body["input"])
        for reader in payload["readers"].values():
            for field in ("beliefs", "claims"):
                if field in reader["state"]:
                    reader["state"][field].sort()
        body["input"] = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        saved[request_key(body)] = observations[idx]
    (fixtures / "responses.json").write_text(json.dumps({"goal_responses": saved}))
    shutil.copyfile(FIXTURES / (case_id + ".json"), fixtures / "extraction.json")
    cfg = {key: case[key] for key in ("personas", "concepts")}
    cfg.update(lang=case["language"], llm={"backend": "replay", "fixtures": str(fixtures)})
    for rules in ({}, {**METHODS, "RED002": {"enabled": True}}):
        cfg["rules"] = rules
        path = Path(tmp, "config.yaml")
        path.write_text(yaml.safe_dump(cfg))
        cmd = [".venv/bin/brainlint", "check", str(GOLDEN / case["text"]), "--config", str(path)]
        for args in (["--format", "json"], ["--explain"], []):
            assert subprocess.run(cmd + args).returncode in (0, 1)
PY
```

Full suite on the mixed-mode revision: 193 tests passed offline.
