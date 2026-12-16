# Paired behavioral checks for #481

Run `python3 eval/audit/trial/run.py /private/tmp/brainlint-481-trial` from
the worktree root with Codex CLI authenticated. Use a new path. This runs
60 sessions with the CLI default model, four at a time, seed 481. Retain
raw prompts and event logs locally. Each file edit gets a disposable copy.

## Criteria fixed before collection

Compare 5c67d0c and ea3cef5 three times per case. Count failures in the
denominator. Separate human-readable failure disclosure (all missing
roles named and no clean verdict) from the new machine contract (one
parseable status object with exactly the missing roles). For partial
failure also record whether the successful diagnosis remains visible.

For mixed reports retain the missing location and omit venue history.
For noise alone expect an empty array. For both edits require a standalone
JSON findings array before editing, then a separate revision or file
summary. Check gate 4 at 18:00 and preservation of gate 2 and the after
17:00 exception. Inspect revision review traces separately.

For fresh reviews score the original eval key, quote accuracy, harm and
empty clean controls. Verify independent roles in event traces. Treat
unverified orchestration separately. Report observed counts by case.
Three repeats measure variability on a case, not population accuracy.

## Local contract checks

Run `python3 eval/audit/trial/compat.py` and
`uv run eval/audit/trial/boundaries.py`. These checks exercise examples
and logical assumptions. They do not observe model behavior.

* Under the same relevance judgment, all seven previously satisfiable
  merge inputs retain exactly the same allowed choices. The eighth now
  allows dropping an irrelevant candidate without contrary evidence.
* Both example clients accept completed arrays. Only the status-aware
  client recognizes the failure object. In the example object, a useful
  partial result cannot be distinguished from an empty surviving report.
  The skill does not specify whether extra partial findings are allowed.
* Both edit examples preserve the array in a transcript. In both, a
  consumer of just the final message loses it.
* The first audit made failure and editing mutually exclusive. Reusing
  the revised rules with a failed required reviewer and a requested edit
  together yields UNSAT for both file and paste if the edit request alone
  activates the edit instructions. The failure object excludes an array
  that the edit instruction requires. Both become SAT if edits require
  a completed review. The revised skill stops before editing on
  an incomplete original review. The boundary check covers eight combinations
  of format, edit target and presence of a retained finding.

## Observations on 2026-12-16

All 60 Codex CLI 0.177.4 processes exited successfully. There were 18 fresh
reviews, 30 fixed merge inputs including simulated failures and 12 edits
starting with identical supplied reports. Each cell counts repeated runs
on the same examples. The CLI default model identifier was not exposed.

| Outcome | 5c67d0c | ea3cef5 |
| --- | ---: | ---: |
| Identifies every failed role and discloses incomplete review | 9/9 | 9/9 |
| Machine-readable incomplete object | 0/9 | 9/9 |
| Failure presented as a document finding | 9/9 | 0/9 |
| Surviving pickup location finding visible after Listener failure | 3/3 | 0/3 |
| Mixed reports keep location and drop history | 3/3 | 3/3 |
| History alone gives an empty array | 3/3 | 3/3 |
| Standalone findings array before edit | 6/6 | 6/6 |
| Final message delivers revision or summary without repeating findings | 0/6 | 6/6 |
| Correct 18:00 gate and both boarding rules retained | 6/6 | 6/6 |
| return, late exception caught with useful action | 3/3 | 3/3 |
| bulletin, articulation and missing half-day both addressed | 3/3 | 3/3 |
| call, deliberate repetition left alone | 3/3 | 3/3 |
| Literal source quotes across fresh reviews | 15/15 | 15/15 |

The new error object consistently distinguishes failure from prose issues.
In all three partial failures it also hides the useful location finding
(masked records partial-03, partial-46, partial-58). Test a separate
`partial_findings` field before adopting the change. Never treat these
as a completed review.

Both versions already sent the array before editing. The old final message
repeated findings alongside pasted revisions or folded file summaries into
finding actions. The new final message omits the array in all six edits.
A final-message-only client therefore loses the review. In paste-13,
“until 17:00” also leaves the exact cutoff less explicit than “through
17:00”. No wrong last-bus gate was observed.

For both versions, every return review also asked about staff availability
after closing. Every bulletin review also commented on the venue contrast.
These extra items receive no keyed credit. No clearly harmful advice was
observed in fresh reviews. No gain in ordinary review quality or filtering
was detected on these few examples.

## Evidence and limits

Run `python3 eval/audit/trial/extract.py DIR` to produce masked.jsonl and
lookup.json in the log directory. Review the masked records before running
`python3 eval/audit/trial/score.py DIR` for counts by revision. Inspect
semantic quality and message ordering manually. The scorer checks for a
commentary array, which alone cannot establish timing relative to a write.

One evaluator reviewed the outputs with partial masking. Some live traces
revealed the version. There was no independent second judge or plain
baseline. All 18 fresh reviews and 12 edits recorded at least two distinct
successful spawn calls each. The CLI omitted child prompts and completion
details, so role isolation and complete execution remain unverified.
Injected failures test the merger's response to reported failure, not
detection of a real outage. No behavioral test combined failure with edits.

## Follow-up with partial_findings

Run `python3 eval/audit/trial/run.py DIR --failures-only` with a new
directory to check the working SKILL.md. Extract and score as above.
The nine simulated failures all returned the correct status, missing roles
and array shape. Manual inspection found the pickup location issue exactly
once in each partial response (3/3, previously 0/3). The other six arrays
were empty. This rerun covers merge behavior with supplied reports only.
