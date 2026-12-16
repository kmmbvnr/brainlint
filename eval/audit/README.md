# Can Brainlint follow all three sets of instructions?

Run this development check from the repository root. The script pins Z3
in an isolated uv environment. Normal reviews need no solver.

```sh
uv run eval/audit/check.py -v
```

An optional path selects another SKILL.md. Each modeled passage must
occur exactly once, including line breaks. Review the translation after
any change to the surrounding instructions. New rules need manual modeling.

## Revised instructions (#481)

All 16 output cases and all 8 merge cases now admit a response. Every
modeled rule is reachable. Success requires an array, failure requires an
incomplete status object and requested edits follow in a separate message.
This assumes a host that supports multiple messages. The merger may record
lack of audience impact as a reason for omission.

The forced conflict below remains a negative control. To reproduce the
original analysis with its matching model, run from the repository root.

```sh
baseline=$(mktemp -d)
git show 5c67d0c:eval/audit/check.py > "$baseline/check.py"
git show 5c67d0c:SKILL.md > "$baseline/SKILL.md"
uv run "$baseline/check.py" "$baseline/SKILL.md"
```

## Original results for 805b412

Six inputs expose conflicts under strict readings. All six admit a response
under plausible alternative readings. The clearest practical risk is a
failed review reported as an empty array to a caller expecting JSON.

| Reading | Satisfiable inputs | Blocked rules |
| --- | ---: | --- |
| Force both roles even for Reader alone (negative control) | 1/2 | Only Reader |
| Narrow requests override the default (positive control) | 2/2 | None |
| One JSON array for the entire response | 7/12 | None |
| JSON applies to the findings payload alone | 12/12 | None |
| Exhaustive list of reasons for omission | 7/8 | None |
| Relevance is an additional reason for omission | 8/8 | None |

The controls deliberately vary the scope of the default at lines 13–16.
The explicit exception supports the second reading. No unconditional
contradiction or unreachable rule was established in the selected passages.

## Original ambiguities and regression cases

1. **Failed JSON review** (lines 22–24, 153–164, 171–174). Fail Reader,
   Listener or both with no surviving findings. A failure notice has no
   source quote or audience consequence. Encoding it as a finding would
   invent a diagnosis. A single findings array cannot both identify the
   missing roles and remain empty. For a caller with one response channel,
   define a distinct failure result, such as an error object naming the
   missing roles. Test that a completed clean review still returns `[]`
   and that the caller treats the failure as incomplete.
2. **JSON plus edits** (lines 30–33, 167–168, 171–174, 214–215). Request a
   real change to pasted text and then to a file. Check that the findings
   parse independently, precede edits and contain no replacement prose.
   Check for the revision or section summary separately. A separate message
   or artifact resolves the conflict only if the host supports it. Specify
   a combined response format if a single payload must carry both.
3. **Speculative omission** (lines 125–127, 134–135). A reviewer asks for
   the history of a venue in pickup instructions. Nothing in the draft
   refutes the request, no other finding covers it and no consequence for
   pickup is given. Explicitly allow the merger to record lack of relevance
   as its reason for dropping the request. Pair this with a missing pickup
   address that actually prevents collection.

## Model boundaries

The output cases cross text and JSON with a completed review, three
required-role failures without findings, two single-role failures with a
retained finding and two successful edits. The model tracks whether the
partial array is nonempty. Content and multiplicity require separate checks. Failures are evaluated
before editing. A notice represents identification of all missing roles.
The model checks whether required content can be delivered, assuming
status and edits are outside the findings schema. It does not validate
JSON syntax, timing or agent execution.

The merge cases independently vary duplicate coverage, defeating evidence
and a speculative request without a concrete consequence. Each case
concerns one candidate. The model checks permission to omit and the duty
to drop irrelevant requests. It leaves other merge decisions free.

Each check fixes the inputs and asks whether any response satisfies every
implication. For each failure, the script prints one inclusion-minimal
conflict with source lines. A rule is reachable if its guard holds in at
least one compliant case. A blocked guard occurs only in failing cases.
An untested guard, changed conflict set, unexpected reachability result,
missing passage or unknown solver result fails the run. Expected conflicts
are regression fixtures and give a successful exit.
