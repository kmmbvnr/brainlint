# Brainlint

**Can someone follow this on the page and by ear?**

Brainlint is a single skill for reading and listening. It combines
comprehension checks with [Airlint](https://github.com/kmmbvnr/airlint)'s
approach to phrasing, articulation and rhythm. It gives one review in
the order people encounter the text.

For an essay, it looks for places where a reader has to guess or backtrack.
For a talk, it also checks what the audience can follow in one hearing
and where a speaker might stumble. Tell it the audience, what they need
to understand and how they will encounter the words.

## Try it

Copy [SKILL.md](SKILL.md) into a folder named `brainlint` in your agent's
skills directory. For a personal Codex installation, run this from the
repository root.

```sh
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills/brainlint"
cp SKILL.md "${CODEX_HOME:-$HOME/.codex}/skills/brainlint/SKILL.md"
```

Start a fresh conversation with access to the draft.

> $brainlint Review guide.md for a new volunteer who needs to publish
> Saturday's map and handle a cancellation after printing.

> $brainlint Проверь инструкцию для нового администратора. Ему нужно
> открыть запись и проверить подтверждение, не потеряв свободные места.

> $brainlint Проверь текст аудиогида. Где диктору будет трудно произнести
> фразу, а посетитель может потерять нить, пока ищет экспонат?

In a chat without skill support, paste the instructions from `SKILL.md`
along with the reader, their goal and the text. The skill runs in the
host model. It needs no separate service or credentials.

## Examples

A draft says “Submit the request before the cutoff.” The next paragraph
explains how to submit it but gives no deadline.

- **Quote** — “before the cutoff”
- **Reason** — A first-time applicant cannot tell if today's submission
  will qualify.
- **Action** — Ask the author where the current deadline and time zone
  are published. Link that source before the submission step.

In a live bulletin, “The sixth strict stress test starts at six” creates
two separate risks. A speaker has to move through several similar sounds
in quick succession. A listener also needs to know which six o'clock.
Separate the test name from the start time and ask the organizer to
confirm morning or evening.

Ask for JSON to receive an array of `quote`, `reason` and `action` objects.
A separate editing pass can apply the findings after the author verifies
the facts.

## Check the skill

[Evaluation guide](eval/README.md) · [Sample documents](eval/texts/)

The skill predicts likely difficulties from text. It cannot measure
a speaker's breathing or prove that a listener understood a recording.
Check the edit with actual readers or listeners before claiming it helps.
