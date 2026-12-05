# Reader pilot for tutorial articles

This packet is ready for a facilitator to use after recruitment authorization. **Human sessions completed: zero.** The outcome of the pilot is whether a frozen warning anticipates the first difficulty a consenting reader identifies, with the right reason. A second outcome is whether the reader can explain the mechanism after reading. Each can occur without the other.

## Prepare the two packets

From the repository root, run the following command with a new directory outside the repository. It needs only Python's standard library.

```sh
python3 qa/reader-pilot/prepare.py /tmp/brainlint-reader-pilot
```

Give the participant only the consent/instructions and assigned article from `reader/`. Use a renderer with the original layout, tables and code blocks. The facilitator can locate a selected phrase in the original Markdown after the reading. Keep the scorer files, retell prompts, rubric, issue discussions and D9 annotations away from participants. Keep predictions hidden from the facilitator and the first response coder until the session record and retell score are locked.

The three complete English texts cover an index lookup, the event loop and a pronunciation linter. They vary in length and structure; none requires software installation. The program checks the exact source bytes against the D9 manifest. Predictions are the ordered ordinary CLI warnings for the published document persona on efb0d312ed812c3d4fdbe6c6bb283eb7b1459c7b, frozen in the D9 archive before recruitment. The single CLI persona per article generally represents a newcomer to the topic. Its outputs are fixed for both experience groups. Differences between groups measure how well that prediction transfers.

## Assign readers

After authorization, aim for 5–10 consenting adults comfortable reading technical English. Draw from readers able to follow a short code example. Ask which of these specific articles they have seen; omit familiar articles for that person. Ask separately for each eligible topic whether they have independently used or reviewed the mechanism and for a brief description of the activity. Classify practical prior use as experienced, no prior use as novice, and a mixed or unclear answer as uncertain. Preserve uncertainty. Avoid explaining the mechanism in the screening question.

Assign up to two unfamiliar articles to each reader. Cycle through AB, BC, CA, BA, CB, AC, then repeat. Within eligibility, prioritize the least represented article/prior cell, breaking ties by the cycle. Aim for at least one novice and one experienced reading per article. Report any empty cells. Offer a break after the first article. Count unique people and readings separately.

## Facilitate and lock the observation

1. Read the consent text and obtain a verbal yes before recording anything. Use a random code, with one blank record per reading. Store completed records privately outside version control. Return the code to the participant. Honor withdrawal before aggregation and delete the underlying session notes after anonymous aggregation.
2. Show the task and full article. If the reader signals difficulty, ask “Which words brought you back or made you pause?” and “What were you trying to work out there?” Capture the first event, its exact source phrase and the reader's words. Record whether the event was self-reported or the facilitator actually saw a return. A visible reread alone establishes a behavior, not confusion or its cause. Ask neutrally whether a later passage resolved it and where. Keep the first event even if the later passage helped.
3. After reading, ask whether an earlier difficulty went unmentioned. Mark retrospective reports as such. Retain any disagreement about which event came first. If the reader reports a smooth read, record that explicitly. If the session ended early, record the last line reached and the unknown outcome separately.
4. With the article closed, ask the article's retell prompt below without giving hints. Record a short de-identified account in the reader's words. Score from that account and record the phrase supporting the score. Then lock the record before opening any prediction. Give the reader the option to reopen the article afterwards.
5. An independent scorer compares the locked observation to the article's frozen JSON using the rules below. When two scorers disagree, preserve their initial decisions and reasons, then record the agreed decision or unresolved status. A single available scorer records that limitation.

| Article | Retell prompt after reading | Credit for mechanism and consequence |
|---|---|---|
| A | How could an index change what happens when a page looks up one email address? What happens when an indexed value changes? | The database can locate matching rows through the index, and changing the value requires maintaining the index. |
| B | One coroutine starts a slow request. When could another coroutine make progress? What would change if the first called a blocking sleep? | An await that suspends the first task lets the loop schedule another ready task; blocking the loop thread prevents other tasks on it from running. |
| C | The phrase “sixth strict” triggered a finding. Why would separating the words change the result, and what would you check? | The check concerns consecutive consonants at the word boundary. Separating the words removes that junction; compare the original and changed phrase under the same settings. |

Score the retell as complete (both components correct), partial (one correct with no contradiction), mistaken (an explicit contradiction), or unassessed (declined, incomplete session or insufficient answer). Retain the evidence and any accurate component alongside a mistaken score. A correct retell does not erase an earlier difficulty.

## Compare with the frozen predictions

Use original source lines and, where a line has several sentences, the participant's quoted phrase. Require a shared sentence or phrase plus a warning whose proposed edit addresses the reader's stated reason for the primary agreement. Record the warning's one-based CLI ordinal. Score the first emitted warning and the first matching warning anywhere separately. A different reason on the same line earns location-only credit. A nearby sentence that explains the cause belongs in notes. If a phrase cannot be anchored or the reason is missing, mark the corresponding comparison unknown.

For each fully read article, log all remaining warnings as confirmed useful, reader explicitly found that passage clear, duplicate of an identified warning, or unassessed. Collect optional passage-specific clarity feedback only after first difficulty and retell are locked, using neutral source excerpts without warning text. A smooth overall read alone does not refute every warning. Track unflagged reader difficulties, absent warnings on smooth reads, later repairs, first-pass vs retrospective reports and disagreements. Partial sessions can contribute an observed first event but cannot establish smooth reading of the whole article.

Present counts by article and prior with denominators for completed readings, reason-codable first difficulties, smooth readings and assessed warnings. Report the strict first-warning matches and any-warning matches over reason-codable difficulties; report justified silence over complete smooth readings separately. Retell scores use assessed retells as denominator. Keep unknowns and missing cells visible. This exploratory convenience sample cannot estimate population accuracy or establish that editing improved comprehension.

The blank forms are [reading.csv](reading.csv) and [comparison.csv](comparison.csv). Use as many comparison rows as needed for each reading. The [dry check](dry-check.md) exercises the forms and records synthetic decisions separately.
