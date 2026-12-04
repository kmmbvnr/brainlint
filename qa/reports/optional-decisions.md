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
