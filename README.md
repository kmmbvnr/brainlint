# Brainlint

**Where will this reader lose the thread?**

Brainlint reviews a draft from the perspective of someone trying to do
something. It returns the passage, the decision that has become difficult
and a concrete question or next step for the author.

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

In a chat without skill support, paste the instructions from `SKILL.md`
along with the reader, their goal and the text. The skill runs in the
host model. It needs no separate service or credentials.

## Example

A draft says “Submit the request before the cutoff.” The next paragraph
explains how to submit it but gives no deadline.

- **Quote** — “before the cutoff”
- **Reason** — A first-time applicant cannot tell if today's submission
  will qualify.
- **Action** — Ask the author where the current deadline and time zone
  are published. Link that source before the submission step.

Ask for JSON to receive an array of `quote`, `reason` and `action` objects.
A separate editing pass can apply the findings after the author verifies
the facts.

## Check the skill

[Evaluation guide](eval/README.md) · [Sample documents](eval/texts/)

The examples test behavior on known cases. Real readers may struggle
elsewhere. Check their task outcomes before claiming an edit helps.
