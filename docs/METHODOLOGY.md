# How the team works

Copied from Airlint (2026-12-04). Issue links (#208, #210…) point to the Airlint repository; brainlint has no marketing role yet.

The project manager (PM) coordinates development, QA, research and marketing. Each executor has a role session and a Git worktree. A direct message can start or redirect work. The issue and its linked PR contain enough evidence for someone else to resume it. [Current workflow](WORKFLOW.md)

## Working principles

- **Use the issue as the log.** Record the plan, commits, decisions and reasons. When a command fails, give the command and the relevant error.
- **Give each issue one deliverable and a completion condition.** For example, ask QA to replay a reported bug on a named PR and post a verdict. The PM adds work to the ready queue when there is a concrete assignment.
- **Get scope from the issue before editing.** Anyone can investigate read-only or open a proposal. Code, docs, fixtures and release changes need a GitHub issue with PM authorization. A PM-authored or PM-triaged ready issue with scoped acceptance criteria is sufficient. The executor chooses implementation details and commits within scope. If a finding requires broader changes, record the proposal and wait for the PM to authorize the new scope in the issue before making those edits.
- **Keep the current specification in the issue.** Update the issue body or link prominently to the decision comment that states the current behaviour. Link dependencies, the implementation PR and validation evidence. When a decision changes, link the new and old issues in both directions (“supersedes” and “superseded by”). Preserve the earlier rationale. The [concept log](CONCEPT.md#decisions-log), research reports and parameter tables supply historical context and measurements.
- **Separate the author's experience from the implementation claim.** A green test can establish that a rule fired at the specified span. QA reads the passage and asks whether the warning helps the author. Use those observations or a verified research source when changing thresholds.

## Roles and handoffs

| Role | Responsibilities |
|---|---|
| PM | Sets priorities, assigns issues, reviews the diff, CI and acceptance evidence, and decides when to merge. Maintains the top-level project documents. |
| Developer (`role:dev`) | Owns `src/`, unit tests in `tests/`, CI and packaging. Supplies a tested implementation and reproduction commands. |
| QA (`role:qa`) | Prepares controls in `tests/golden/`, tests the CLI or API as a user, records findings in `qa/`, and files bugs. Can independently check a reproducible fix before merge. Evaluates integrated features on real texts after merge. |
| Researcher (`role:research`) | Verifies sources and parameter choices in `docs/research/`. Maintains licensed texts, provenance and expected outcomes in `corpus/`. |
| Marketing (`role:marketing`) | Works in a separate session and `.worktrees/marketing`. Prepares drafts in `docs/marketing/` and assigned public-facing copy in a PR. The owner controls external publication. |

An available issue carries `status:ready`. Newly reported issues from real tool usage start with `status:triage` (never `status:ready`) until evaluated. Claim a ready issue by switching `status:ready` to `status:in-progress` and commenting `Taking this (<role>)` with a plan. Use `status:blocked` for a blocked dependency and `question` when a PM decision is needed. After the final push, set the issue to `status:review` and link the PR. Read any review feedback before taking another task.

### Triaging issues from real tool usage

Issues created from real-world use of Brainlint — external bug reports, author runs, or ad-hoc QA observations — **always enter evaluation first (`status:triage`)** rather than going straight into implementation (`status:ready` / `status:in-progress`).

During triage, evaluate and record on the issue before any code, prompt, or fixture edits:

1. **Validity and reproduction**: Confirm whether the report reproduces on current `main` and represents a general defect rather than a one-off passage quirk, user-config error, or duplicate of an existing issue.
2. **Concept and D27 fit**: Name the general reading or editorial relation that is broken (never a fix tailored to the reported text) and identify the risks — e.g. whether a proposed fix could trade detection recall for edit quality or introduce false positives on controls.
3. **Decision and scoping**:
   - **Approve for work**: swap `status:triage` for `status:ready`, tighten the acceptance criteria and independent EN/RU controls, note design guardrails (e.g. fallback/retry instead of dropping valid detections), and record a live API budget cap if model calls are needed.
   - **Split**: move distinct out-of-scope observations into separate `status:triage` issues.
   - **Decline**: close with `wontfix`, `duplicate`, or `invalid` and state the reason clearly in the thread.

### Researching a reader-model question

Use web search and a browser to investigate public research as part of the assignment.
Start with the reader behavior in question. Open the original paper, dataset documentation
or tool repository and check what the authors actually measured. Record the link, the
unit of observation (word, sentence, passage or reader), and how the result bears on the
first place a reader may lose the thread. For example, a return eye movement identifies
a location worth investigating. To attribute it to a missing premise, look for evidence
about what the reader was trying to connect there.

Use [the prior-work review](research/related-work.md) and
[the owner's map of five research directions](https://github.com/kmmbvnr/brainlint/issues/124#issuecomment-7415461217)
to find relevant leads. A useful finding can suggest a candidate algorithm, an independent
baseline, a diagnostic control, or a reason to drop a proposed metric. Explain how to test
it on a new passage and what result would count against it.

Keep unit tests network-free and replay saved responses for reproducible comparisons.
Use public or independently authored examples in searches and external tools. Keep
local-only author passages and their traces in the local evaluation. Follow the issue's
approved budget for paid model calls. Ordinary public web research is part of the role.

### Reproducing a bug and checking the fix

1. Record the failing input, revision, public entry point, relevant language/backend and observable result. Freeze the original text before editing either it or the implementation. For a published or private document, record its revision or checksum and use a redistributable regression fixture in the repo.
2. Run the same input on the proposed fix. Include a control for behaviour that should survive. For example, suppressing a spoken URL should remove the false alarm on the URL while preserving a genuine warning and its original offsets in the prose that follows. [TXT URL fix, #208](https://github.com/kmmbvnr/airlint/issues/208)
3. For an independent pre-merge check, QA names the exact PR head SHA, command and verdict. A failure on an already claimed fix returns the issue to `status:in-progress`. The developer updates the same PR and QA retests the new SHA. An unclaimed actionable bug gets `role:dev`, `bug` and `status:ready`. In #210 the original article passed, but QA caught a regression that silenced ordinary filename captions. The retest checked both the captions and the article. [Rework and retest, #210](https://github.com/kmmbvnr/airlint/issues/210)
4. After merge, QA assesses user-visible changes on real texts using the [writer's rubric](../qa/RUBRIC.md). Report useful findings, false alarms, misleading messages and misses. File follow-ups with the exact text and expected behaviour.

When marketing rewrites the same file developers use for a regression test, identify the two inputs explicitly. For #215 QA captured the release README on commit `eb60ec7` and recorded its English rules and Kokoro findings. The #214 before/after comparison measures editorial changes on the actual Markdown. Freezing the first input lets the team attribute a change to the parser or to the wording. [Parser regression, #215](https://github.com/kmmbvnr/airlint/issues/215) · [README revision, #214](https://github.com/kmmbvnr/airlint/issues/214)

### Testing whether a rule improves across documents

Use the original 12 AI-written documents as a recurring check on the author's
task. Run the ordinary CLI on whole documents in reading order. Compare its
locations, reasons and proposed edits with the 34 QA annotations. Review extra
warnings in context and check the passages QA recommended keeping. Report
disabled rules and annotations outside the rule set separately. The annotations
record QA's predictions about readers. [Original evaluation protocol](https://github.com/kmmbvnr/brainlint/issues/261)

To claim a general improvement, freeze the candidate before independent QA
reveals scores on fresh passages. Include multiple text families, a genuine
gap and a clear passage where an edit would waste the author's time. Compare
baseline and candidate on the first useful edit (location, reason and action),
missed gaps and unnecessary edits. Give the number of distinct passages as
well as the number of reader profiles tested. Publish known-case and fresh-case
scores separately. Limit the acceptance decision to the behavior that transferred.

For example, the calibration change helped both readers on one familiar passage
and missed all eight fresh cases requiring a warning. The team kept it out of
the default rules. The task-operation study likewise scored the first useful
warning, since a later correct remark can follow an earlier harmful instruction.
[Calibration comparison](https://github.com/kmmbvnr/brainlint/issues/254) · [Task-operation study](https://github.com/kmmbvnr/brainlint/issues/228)

#### Numeric promotion bar and sealed-panel lifecycle (#361)

Promoting a rule or decider change to default (`enabled: true` or `decider:`) requires:

1. **Sealed non-mirrored panel:** At least **8 genuinely distinct topics** across both supported languages (`en` and `ru`, e.g., 4 EN + 4 RU) — mirror translations count as a single topic, never two. Freeze the panel, ground-truth key, and runner with SHA-256 *before* making any live API call. Once unsealed and scored, retire the panel from future gating and publish it.
2. **End-to-end production path:** Promotion gates must run the shipped CLI/pipeline end-to-end (`decider: luna`). Studies using hand-written or substituted extractions are labeled diagnostic-only and cannot close a product promotion issue.
3. **Mandatory standalone LLM baseline:** Every promotion benchmark includes whole-document standalone flagship (`gpt-6-astra`) and base (`gpt-6-luna`) baselines on the exact same sealed panel.
4. **Separate metrics (never hide 0% recall behind silence):** Always report **positive recall**, **expert silence**, **clean-control silence**, **helpful share (precision of emitted findings)**, **harmful edits**, **cost (USD)**, and **latency (s)** separately.
5. **Numeric bar & `k=3` variance check:**
   - **0 harmful edits** across the panel;
   - **Helpful share ≥ 50%** on emitted findings;
   - Real-world long-document stress check (D9) showing bounded warning volume without false-alarm spam;
   - **`k=3` independent uncached runs** reporting mean ± SD to expose run-to-run variance before locking defaults.

#### Re-recording rule for `LunaDecider` CI fixtures (#381)

CI gates the default `decider: luna` path offline (`BRAINLINT_OFFLINE=1`, zero network) by replaying recorded responses for all 30 golden cases (`tests/fixtures/luna_gate/goldens.tar.gz`) and all 12 D9 documents (`tests/fixtures/luna_gate/d9.tar.gz`) against `qa/baseline/quality.json`.

A prompt or model change intentionally changes request cache keys so offline replay misses until re-recorded via `scripts/record_luna_gate.py`. Any PR that re-records `LunaDecider` CI fixtures or updates `qa/baseline/quality.json` must:

1. **Report the full before → after metric diff in the PR body**: show per-rule golden hits/misses/FP (including `ok`) and D9 exact/overlap/docs-hit/warnings, accompanied by a `Quality baseline reason: <explanation>` line.
2. **Separate recording commits from code changes**: commit re-recorded archives in a dedicated commit (or have a second session re-record) so reviewers can distinguish code regressions from model/prompt shifts.
3. **Separate key edits from model/prompt changes**: whenever a golden metric moves, report the delta caused by golden-key edits separately from the delta caused by model or prompt changes (e.g., `LOD003 FP 25 → 17 = -6 key edits, -2 model/prompt`).
4. **Interpret diffs against the `#412` run-to-run noise band**: measured across 3 identical uncached `decide-v7` runs (`docs/research/recording-noise/`), single-run spans are:
   - Golden: `LOD003 FP` span `6` (`14..20`), `ok` span `7` (`278..285`), `REF001 FP` span `2` (`1..3`), `MIS001 hits`/`LOD002 FP`/`RED001 FP` span `1`; `LOD002`/`LOD003`/`REF001`/`RED001` hits span `0`.
   - D9: `exact` span `4` (`12..16`), `overlaps` span `7` (`12..19`), `docs_hit` span `1` (`9..10`), `warnings` span `15` (`110..125`).
   - Any single-run before → after diff inside its band must be reported as **"within run noise"**. For claims moving wide-band metrics (`golden LOD003 FP`, `golden ok`, `D9 exact/overlaps/warnings`), research PRs report **`k ≥ 2` recordings** (or a `k = 3` sealed panel).

### Accepting work and publishing a release

The PM can accept a packaging or documentation PR after checking the artifacts. Uploading a package or publishing an announcement requires the owner's direction. If the owner directly authorizes a release, the PM records the target, scope and authorization in its issue before execution. For Airlint 0.1.0, research checked the primary citations, built the wheel and source distribution, rendered the packaged README, fetched its demo anonymously, and installed the wheel in a clean environment. A live install from the index belongs to the publication step. The same distinction applies to reviewing marketing copy and sending it to an external audience. [Release preparation, #211](https://github.com/kmmbvnr/airlint/issues/211) · [GitHub release](https://github.com/kmmbvnr/airlint/releases/tag/v0.1.0) · [PyPI release](https://pypi.org/project/airlint/0.1.0/)

## Working with Git

The PM uses the root checkout on `main`. During setup the PM creates a worktree per role and adds `.worktrees/` to `.git/info/exclude`. For example, from the root:

```sh
git worktree add --detach .worktrees/dev origin/main
```

Executors keep their assigned worktree between issues. Check its status before switching branches so pending edits stay with the right task. From the developer worktree, for example:

```sh
git status --short --branch
git fetch && git switch -c dev/208-skip-urls origin/main
# After editing, testing and committing:
git push -u origin dev/208-skip-urls
```

Use `<role>/<issue>-<slug>` branch names and start commit messages with `#N:`. Push the named role branch. Leave the root checkout and other roles' worktrees to their owners. Executors never push to `main`, merge their PRs or force-push another person's branch. If an agreed stacked change depends on an unmerged PR, record the dependency and rebase the dependent branch after merge. Use `--force-with-lease` when updating your own rebased branch.

Open a focused PR with `Closes #N` when it completes the issue. The PM can inspect a branch in a separate temporary worktree, run tests and check the feature manually. Remove the temporary review worktree afterwards. The PM squash-merges when the issue is ready for review and its acceptance criteria are met.

## Historical PM loop

The first Airlint sessions used Claude, a ten-minute cron prompt and a one-minute Monitor poll. The example below records that setup, including the **original** post-merge-only QA policy, queue-filling rule and inactivity timeout. Current assignments can run in Codex or Claude and arrive directly from the PM. Use the roles and review procedure above for current work.

```text
PM check-in for <owner>/<repo> (you are the project manager; see docs/WORKFLOW.md).
Run `gh issue list --state all --json number,title,labels,state,updatedAt` and
`gh pr list --state all --json number,title,state,isDraft,headRefName,updatedAt`, then read new
comments on recently updated issues/PRs. Then:
(1) answer issues labelled `question` and remove the label;
(2) review PRs whose issue is `status:review` yourself: check out the branch in a scratch worktree,
    run the tests and the issue's acceptance checks, check the diff against the acceptance criteria
    and that the issue thread has a progress log with commit links; squash-merge (QA does NOT gate
    merges), or request changes with concrete comments and set the issue back to status:in-progress;
(3) after a user-visible feature merges, create a concrete QA issue "[qa] Evaluate <feature> on real
    texts" (rate every finding with the rubric, smoke list, top false positives and misses, file
    bug/tuning issues);
(4) when an issue's dependencies are closed, switch it from status:blocked to status:ready;
(5) keep every role's queue non-empty; NEVER create open-ended issues: each issue has one result,
    a checklist and a "done when";
(6) create detailed new issues for follow-ups, bugs and gaps;
(7) flag executors who claimed an issue but have not commented for 30+ min.
Finish with a 3–5 line summary for the user. If nothing changed, say so in one line.
```

The Monitor example polled for new PRs and comments. The PM used a `PM:` prefix so the filter could skip its own comments. Run this shell example from the repo with its GitHub slug substituted for `<owner>/<repo>`.

```sh
last=$(date -u +%Y-%m-%dT%H:%M:%SZ); seenpr=" $(gh pr list --state all --limit 200 --json number --jq '[.[].number|tostring]|join(" ")') "
while true; do now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  gh api "repos/<owner>/<repo>/issues/comments?since=$last" --jq '.[] | select(.body|startswith("PM")|not) | "comment on #\(.issue_url|split("/")|last): \(.body|split("\n")[0]|.[0:120])"' || true
  for p in $(gh pr list --state all --limit 200 --json number --jq '.[].number'); do case "$seenpr" in *" $p "*) ;; *) echo "new PR #$p"; seenpr="$seenpr$p ";; esac; done
  last=$now; sleep 60; done
```

## Executor prompts

Start the role session in its worktree. The original Claude example used `cd <repo>/.worktrees/<role> && claude` followed by `/loop 5m <prompt>`. A Codex session can instead continue when the PM sends its next assignment.

### Shared prompt

```text
Read docs/CONCEPT.md and docs/WORKFLOW.md. Work in <repo>/.worktrees/<role>.
Main is checked out in the PM's folder. Leave other worktrees alone.
Check review feedback on your claimed PR first. For new work, list the queue:
gh issue list --label role:<role> --label status:ready
Take the lowest-numbered PM-authorized ready issue whose dependencies are closed. Claim it and post your plan.
Investigate read-only or propose work freely. Before editing, confirm scope in the issue. If scope changes,
get the PM decision recorded there. Keep the current behaviour, supersession links and evidence in the issue.
Start a branch with git fetch && git switch -c <role>/<N>-<slug> origin/main.
Prefix commits with #N: and push your named branch. Log meaningful steps on the issue:
commit links, decisions with reasons, exact commands and failures.
When done, open a PR, set the issue to status:review and comment with the result, PR link,
verification commands and remaining limitations. Direct questions to the PM with the
question label. Never push to main or merge. Write in the language of the assignment.
```

### Role-specific instructions

- **Developer:** Address requested changes in the existing PR, then return to the ready queue. Keep changes within the assignment.
- **QA:** Judge what a writer can use from the actual terminal output. Follow [the author’s first-run rubric](../qa/RUBRIC.md#the-authors-first-run), including an independent first reading, silent misses and an edit that would improve or harm the passage. On a bug-fix PR, check the original failure and a case that must keep working. On integrated real texts, read each finding in context and explain when complying would make the writing worse.
- **Researcher:** Use web search and a browser to investigate the question. Follow [the research method](#researching-a-reader-model-question). Open sources before citing them, paraphrase, and mark unverified claims. Give each corpus text a source and license. For generated samples record the model, date and prompt. Share useful drafts early. Raise design-changing findings as `role:research` issues with the `question` label.
- **Marketing:** For a draft assignment, keep drafts in the repository. Describe features that exist and use public professional contact information. Leave posting, sending and account registration to the owner unless explicitly authorized.

## Issue template

```markdown
Depends on: #A, #B
Supersedes: #C (when applicable; link back from #C)

## Goal
Who needs the result and why?

## Tasks / Checklist
1. Give concrete steps, files, commands or thresholds.
2. ...

## Deliverables
- Files or artifacts

## Done when
State the test, command, report or PR that demonstrates completion.

Read first: docs/CONCEPT.md, docs/WORKFLOW.md.
```

Typical follow-ups include a real-text QA evaluation after a feature merge, a developer bug or research calibration issue after a QA report, and a PM decision recorded in the relevant issue with links back to the affected work.

## Starting another project

1. Read the concept and ask the owner about roles, MVP scope, languages and check-in cadence.
2. Agree on visibility. The original private-repo setup used `gh repo create <owner>/<repo> --private` and started with a README, concept and decisions log, and a workflow document.
3. Create role and status labels. Give each initial assignment an outcome. In Airlint the developer scaffolded the project, research checked the stack and sources, and QA built reference cases before implementation.
4. Create the role worktrees, give the owner the prompts and choose how sessions receive assignments.

## Lessons from Airlint

- An open-ended task to check every PR duplicated the PM's review and delayed work. Focused investigations and real-text evaluations gave QA a concrete result to deliver.
- Reading the reference cases aloud exposed eleven problems in the concept before implementation started.
- A PM reply once crossed an executor's final report. Checking PR comments before taking new work and explicitly returning the issue to `status:in-progress` made ownership clear.
- Some model-suggested citations failed verification. Research marked unsupported parameter values as assumptions. Code, model weights and training data needed separate license checks; the project used a subprocess boundary for the GPL engine.
- Tying rhythm thresholds to tank capacity changed two behaviours whenever capacity was tuned. Decision D14 kept rhythm in seconds and tank capacity separately configurable.
- The owner retained API keys and ran external services when needed. Preparing a release or a draft did not transfer those credentials.
- Session limits and restarts interrupted work. In the early loop, thirty minutes of silence prompted the PM to ask the owner to restart the executor. The PM sometimes fixed formatting that blocked CI and recorded the change in the issue. Today an urgent fix follows the same scope rule: use an existing authorized issue if it covers the fix, or have the PM scope one before editing.
- One PR merged while the executor was still pushing changes and the issue was `in-progress`. Two commits needed a second PR. Set `status:review` after the final push, and check the status and head SHA before merging.
