# Does a guided review improve on one request?

[Study #470](https://github.com/kmmbvnr/brainlint/issues/470) · [Frozen plan](protocol.md) · [Guide excerpts and licenses](sources.md)

## Work in progress

This is a research prototype, isolated from the installed CLI. The four
arms use the same texts and profiles. See the protocol for the paired
comparison. No claim about benefit is possible before masked review.

## Trying the offline tool

In a fresh directory use Python 3.12+ and a UTF-8 text file. Supply a
JSON object with goal, prior and belief strings. Leave belief empty if
none is known. Use a new directory per reading. No credentials required.

```sh
python /path/to/guide.py start text.md reader.json
python /path/to/guide.py answer reply.json
python /path/to/guide.py report
```

Each answer is the JSON array requested on the preceding turn. Repeat
the middle command until done. A rejected answer leaves the previous
state intact. Exit codes for report are 0 for no unresolved warnings,
1 for unresolved warnings, 2 for a failed or incomplete review. The
record in reading.json includes trial edits for scoring. The report
returns the reader's difficulty and instructions for an external writer.
Keep the record with the same privacy as the source.

## What the host controls

Claude Code gets only the command `brainlint start` in each guided pass.
The study runner launches an isolated CLI agent for each pass, in a
temporary working directory, with no built-in tools, slash commands,
project settings or prior conversation. Its only tool is a stdio bridge
to the same offline state machine. The reader calls it directly with
start and answer. The bridge cannot open arbitrary files or fetch URLs.
The parent schedules handoffs and reads saved results. The agent must
itself submit the replies and continue through the reading parts.
This tests command-only initiation in a configured host. Discovering
or configuring the tool from scratch is outside the trial.

The host supplies its own runtime framing and tool descriptions.
The archive records visible inputs, exchanges and replies, not opaque
provider context. No hidden reasoning is requested. Without subagents,
a user can run the offline commands, validate replies and produce the
report. Reusing an author conversation would compromise isolation.
An external writer supplies trial edits. The script never rewrites a file.

## Offline checks

From this directory with repository dependencies installed:

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
shasum -a 256 -c run.sha256
python -m pytest -q test_guide470.py
```

## Checkpoint while resolving conflicting scope updates

The assigned grid has 192 cells. The snapshot holds 48 A, 27 B, 25 C
and 27 D attempts. Five D attempts did not complete. The work queue
stopped after the GitHub closure was discovered. No judge ballots yet.
This is an unbalanced subset. Do not infer a winner. The chapter excerpt
from Vue preserves the trailing blank source line in the frozen digest.

To inspect the captured requests offline, use the following from this
directory after setting the environment above.

```sh
python - <<'PY'
import tempfile
from pathlib import Path
import audit470 as audit
audit.ARCHIVE = Path("partial.jsonl.gz")
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / "raw"
    audit.unpack(folder)
    for name, case, arm, _ in audit.jobs():
        if (folder / (name + ".json")).exists():
            audit.replay(case, arm, audit.read(folder, name), True)
PY
```
