# Working on brainlint

Before changing the project, read [the concept](docs/CONCEPT.md) and [the team workflow](docs/WORKFLOW.md#scope-and-decisions), and identify the GitHub issue that records the PM-authorized scope. A PM-authored or PM-triaged ready issue with acceptance criteria is sufficient. Work within that scope in your assigned worktree. If the scope changes, get the PM decision recorded in the issue before the additional edits.

Read-only investigation and proposals are open to everyone. For current behaviour, follow the issue and its linked decisions, implementation and validation.

Never commit API keys or `.env`. Unit tests must not call the network.

Never tailor production behavior to a specific passage, recording or test fixture. This applies to regular expressions, synonym tables, prompts, examples, identifiers and fallback logic. Define the general reading relation a change is meant to detect and test it on independent passages with different wording, objects and outcomes. When the available evidence cannot distinguish the cases, preserve the uncertainty and record the miss. Keep the original regression and expected editorial judgment.
