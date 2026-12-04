# First check and reader setup (#82)

**Pass on integrated main `1c74b0ac04770d6d8dc1a69c1a2b2974428ee557`.** A writer could check a Markdown tutorial before creating a profile, accept the wizard defaults, or describe a Russian reader and see a familiar term stop triggering advice. I ran the installed CLI in an interactive zsh terminal from fresh directories. All responses came from local recordings. This run measures the CLI and reader configuration with fixed extractions.

## English tutorial, before and after setup

With the checkout's CLI and Python on PATH, I ran the following from a clean directory. `QA_REPO` is the absolute path to the checkout.

```sh
unset OPENAI_API_KEY
export BRAINLINT_OFFLINE=1 BRAINLINT_CACHE="$PWD/cache"
cp "$QA_REPO/examples/en/event-loop.md" article.md
brainlint check article.md
brainlint check article.md --backend replay --fixtures "$QA_REPO/examples/en/fixtures/event-loop.json"
```

The cold plain check exited 2 and identified the missing cached response for sentence s1. Replay exited 1 with findings. To exercise the default backend and the literal plain command without a service call, I populated the temporary cache from the same published recording:

```sh
python - <<'PY'
import json, os
from pathlib import Path
from unittest.mock import patch
from brainlint import check_text
from brainlint.llm import OpenAIExtractor

fixture = Path(os.environ["QA_REPO"]) / "examples/en/fixtures/event-loop.json"
raw = {row["text"]: row["raw"] for row in json.loads(fixture.read_text())["extractions"]}
read_cached = OpenAIExtractor.raw_response
def seed(self, messages, sentence):
    key = self.cache.key(self.model, messages, self._options())
    self.cache.put(key, {"raw": raw[sentence.text]})
    return read_cached(self, messages, sentence)

with patch.object(OpenAIExtractor, "raw_response", seed):
    check_text(Path("article.md").read_text(), kind="markdown")
PY
brainlint check article.md
brainlint check article.md --format json
brainlint check - --stdin-format md --format json < article.md
```

The separate CLI processes exited 1. JSON showed English, one primary reader (`target`), ten cache hits, zero calls and zero billed tokens. File and stdin produced the same seven diagnostics in order, with their respective source paths.

For this general reader, I would keep the motivating question on line 4. It already says the page waits for the network. On lines 9–10 a short gloss of `fetch()` and an explanation of what an empty call stack permits would help. The two line 17 warnings request timing information the example and its next sentence already give. Repeating it would interrupt the explanation. On line 22, saying why promise callbacks have a separate queue would help. Introducing rendering before the line 23 recap would also help, since this is the reader's first encounter with that step. The earlier [tutorial evaluation](integrated-reader-advice.md) discusses this passage with other readers.

## Terminal wizard and controls

| Action in a fresh directory | Observed result |
| --- | --- |
| Run `brainlint init`, press Enter at all four prompts, then check the same article with `brainlint check /path/to/article.md --format json`. | Setup exited 0. The generated English general reader had an empty familiarity overlay and a load ceiling of 3. The discovered configuration reproduced the pre-setup JSON summary. |
| Run `brainlint init` again in that directory. | Exit 2 with `brainlint.yaml already exists`. The file checksum stayed identical. |
| In an empty directory, interrupt `brainlint init` at the prompt with Ctrl-C. Repeat with Ctrl-D. | Both exited 2, printed a bilingual cancellation message, and left the directory empty. |
| In another empty directory run `brainlint init`. Enter `ru`, `Разработчик`, `Понять поиск`, and `хеш-функция, массив`. | The prompts switched to Russian. Setup exited 0 and stored both terms at familiarity level 2. File and Markdown stdin checks discovered the Russian reader. |

**Familiarity control.** In the Russian directory, put `Проверьте массив.` in `probe.md`. Use the following one-sentence recording as `probe.json`:

```json
{"extractions":[{"text":"Проверьте массив.","extraction":{"role":"instruction","used":[{"concept":"massiv","surface":"массив","named":true}]}}]}
```

```sh
brainlint check probe.md --backend replay --fixtures probe.json --explain
python - <<'PY'
from pathlib import Path
import yaml
reader = yaml.safe_load(Path("brainlint.yaml").read_text())
reader["personas"][0]["overlay"] = {}
Path("unfamiliar.yaml").write_text(yaml.safe_dump(reader, allow_unicode=True))
PY
brainlint check probe.md --backend replay --fixtures probe.json --explain --config unfamiliar.yaml
```

The discovered reader scored 0/3 and exited 0. With only its overlay cleared, the explicit reader scored 1/3, quoted «массив» in LOD003, and exited 1. Defining an array would slow down the first reader. A short definition could help the second. Keeping the vocabulary identical matters because removing it also changes the evidence available to recognize a technical term. As a separate precedence check, passing the English wizard file via `--config` from the Russian directory selected English. Adding `--lang ru` selected Russian again.

No first-use defect surfaced in these controls. The focused regression command `python -m pytest -q tests/test_first_run.py` also passed all five tests.
