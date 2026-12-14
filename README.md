# ![Brainlint](assets/brainlint.svg)

[![Agent skill](https://img.shields.io/badge/agent-skill-ECEFF4?style=flat-square&labelColor=2E3440)](SKILL.md)
[![18 sample texts](https://img.shields.io/badge/sample_texts-18-ECEFF4?style=flat-square&labelColor=2E3440)](eval/texts/)
[![MIT license](https://img.shields.io/badge/license-MIT-ECEFF4?style=flat-square&labelColor=2E3440)](LICENSE)

Brainlint is an agent skill that reviews your draft for places where a
reader might lose the thread or a speaker might stumble.

Imagine hearing this as you approach a roundabout.

> Take the second exit. If you’re towing a trailer, take the first.

By the time you hear the exception, you may have passed your exit.

## What a review looks like

For that navigation script, Brainlint might give you one note.

- **Quote** — “Take the second exit.”
- **Reason** — The first instruction sounds like it applies to everyone.
  Drivers towing a trailer need to hear about the first exit before they pass it.
- **Action** — Address drivers towing a trailer first, then tell everyone else which exit to take.

Ask for an edit and the directions could read like this.

> If you’re towing a trailer, take the first exit. Everyone else, take the second.

## How it works

A fresh [subagent](https://developers.openai.com/codex/subagents/) reads the draft without your chat history. It can’t fill
in a missing step from something you explained three messages ago.
As it reads, it checks what your audience knows at each point. A mystery
can wait until the last page. A driving instruction has a shorter deadline.

On a second pass, the agent listens for rhythm. Even clear sentences
can wear you out when they all land on the same beat. Sometimes that
repetition helps, as it does when you’re comparing two routes.

For a speech or a script, try saying “the sixth strict stress test”
out loud. Brainlint flags phrases like that and checks what a listener
has to remember after hearing a line once. These are predictions.
A rehearsal will tell you where you actually stumble.

## Try it in Codex

Run this in your project folder with [Node.js](https://nodejs.org/) installed.

```sh
npx skills add kmmbvnr/brainlint -a codex -y
```

Start a new Codex session in the same folder and try this prompt.

> $brainlint Review this radio announcement. Will listeners know when
> to show up? “The sixth strict stress test starts at six.”

By default, you get notes in reading order and your file stays untouched.
If you ask for a JSON review, each item in the array has three string
fields named `quote`, `reason` and `action`.

## Ask for edits

If your project contains a draft called `tour.md`, try this prompt.

> $brainlint Review and edit tour.md for museum visitors listening
> on headphones. Save the reveal for the last line.

Brainlint shows you the findings before editing. To pause there, add
“Wait for my approval after the review.”

Each revision gets a fresh review. If a fix falls short, Brainlint
may try one other approach. For a monotonous paragraph, that means
comparing a small wording change with a different way of grouping the
ideas. On a tie, it keeps the original. You get a summary of the changes
and any issues still open.

[Read the skill](SKILL.md) · [Explore the sample texts](eval/texts/) · [Evaluate a review](eval/README.md)
