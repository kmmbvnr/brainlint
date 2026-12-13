# Reproducing the isolated review

[Scope](https://github.com/kmmbvnr/brainlint/issues/464) · [Freeze](protocol.md) ·
[Host](host464.py) · [Study skill](brainlint-study/SKILL.md)

## What ran

This is a Python host for the study skill, using the Responses API.
Each reader and checker is a stateless agent call with only its own
instructions, schema and supplied data. No tools, author conversation,
files, prior reasoning, key or cross-call conversation identifier.
The model identifier returned was gpt-6-luna. The service did not
return a more specific model snapshot. This tests context isolation on
one API model. A native IDE or CLI agent with automatic context injection
would need its own assessment. No skill was installed.

- A invoked Brainlint check with the original Markdown structure,
  a one-person profile and the Luna decider. See [adapter](cli464.py).
- B received the reader and self-check instructions in one request,
  also the fallback on a host without isolated contexts.
- C gave an independent checker the whole document and valid proposals.
- D made three sequential reader requests. The script sent the visible
  prefix through each third of the physical lines, including earlier text
  again. The requested range advanced. The host recorded each response
  before constructing the next request. No call had a tool to retrieve
  later material. The final checker saw all three sets and the full text.
  D changes both information access and number of requests.

For B through D, the host rejects proposals outside the requested range,
empty reasons or edits and quotations absent from the specified line.
Invalid output consumes resources and receives no benefit. C0 and D0
are the surviving reader proposals before semantic checking. The host
keeps the original diagnosis when the checker asks the author instead.
The archive contains the actual skill inputs, raw visible outputs,
per-call usage, CLI recordings, masked judge responses and four smoke
jobs on an exposed D9 file. After an HTTP 429 the driver paced identical packets to the provider
limit and kept existing votes. The [rejection ledger](rejections.jsonl)
reserves the full estimate for each rejected request separately from
completed calls. The printed ledger charges include smoke
and judgment. Arm tables exclude them.

## Readers and documents

Eight distinct repositories and copyright holders. [Pinned source
URLs and ranges](sources.md) and adjacent MIT notices identify
the original authors. Each excerpt is contiguous. Line breaks and
trailing whitespace were normalized. Four GyverOLED lines lost trailing
spaces after first reading. Their physical numbers and words stayed
the same. Markdown links remain visible. No reader opened linked
resources. Missing answers elsewhere in the project may be outside an
excerpt. This is a selected developer documentation sample. It cannot
represent complete books, all genres or all prior familiarity.

Two fresh agents without conversation history received only the
[first-reading rubric](first.md), profile and numbered text, in separately
shuffled order. They reviewed both profiles, so carryover is possible.
One identified 36 needs and one 37. Their 30 common location and later
resolution pairs include ten pauses. Keep disagreements in the original
ballots. The common key contains multiple needs on one line. A developer
with relevant background can still encounter a genuine gap.

The frozen [masked review](judge464.py) used Luna and Qwen 3.8 27B.
Groq exhausted its 200,000 daily token quota after 42 of 69 Qwen
packets. Four packets needed a further nonempty-span instruction after
three incomplete submissions. The original protocol is incomplete.
The [complete replacement](second464.py) pairs Luna with Claude
Haiku 5.5 throughout. Claude Code 2.1.346 ran with no tools, extensions
from MCP, conversation history or project settings, one turn per packet
in an empty temporary directory. Both judges received all 373 proposals
in independently ordered packets. The extra formatting instruction
requires the changed span even on rejected suggestions.
They saw up to six proposals at once with no arm, rule, key or model ID.
Text and editing style may reveal provenance. Exact duplicates for
the same profile, line, reason and edit share ballots. Judges applied
edits without correcting the authors of those proposals. The diagnosis
requires joint acceptance of need and reason. Usefulness also requires
a solution, preservation and negative harm votes. Joint harm counts
even after a sound diagnosis. Needless means both reject the need and
deny harm. Other unsettled cases contribute only to the inclusive
bound. The belief column asks about explicit conflict at any line.
A silent reading is not proof that the reader understood.

The separate key audit uses [masked reasons](audit464.py) and
[semantic links](links.json). A link requires the reason to describe
the same problem at the same physical line. A plausible nearby location
does not qualify. The original readers independently linked reasons
to marks without arm labels or access to judgment packets. They agreed
on all 80 cases, linking 44. Links use zero-based indices within each case of
[marks.json](marks.json). Finding a mark requires a link and joint
diagnostic acceptance. Fixing it also requires joint useful credit.
Resolved pauses count for detection. An editor may reasonably suppress
them. The first and last covered lines of an excerpt can interrupt a
section, so position is descriptive only.

## Offline commands

At the study revision use the project dependencies. Start with a clean
checkout. The raw directory is scratch space. The archive is restored
once. The replay compares model inputs and outputs, validates quote
checks, reconstructs the ballots, checks costs and replays the CLI.
Unit tests do not call a model.

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python score464.py | diff -u marks.json -
python audit464.py
python audit464.py --match > raw/matches.json
python delays464.py | diff -u delays.md -
python sensitivity464.py | diff -u sensitivity.md -
python report464.py > raw/tables.md
diff -u tables.md raw/tables.md
python -m pytest -q test_study464.py
```

Use [Groq model pricing](https://console.groq.com/docs/models) at the
study rates of $0.80 input and $4 output per million Qwen tokens.
The project meter uses $0.10 and $0.50 for Luna, charging cached inputs
at full price and accounting for cache writes. Independent initial
reading sessions are outside the API meter. Worker elapsed time includes
network time under parallel load, excluding time waiting for a worker.

In the document tables, early, middle and end count misses. The final
list gives opportunities in those thirds and the overlapping subset
with a later answer.
