# Does the example answer the reader's question?

On 2026-12-30, Brainlint identified the missing evidence in all six
reviews that needed it. The same passages drew no findings when the
reader only needed to perform the single task. Keep the current Reader
guidance. These cases give no reason to require a comparison by default.

## Merged reports

Each [profile](../README.md#check-what-an-example-demonstrates) ran three
times with the skill at `4b2d84b`. Only the goal changed between the two
reviews of each original. The table controls kept the decision goal.

| Profile | Diagnosis hits | Useful hits | Comments | Empty reports |
| --- | --- | --- | --- | --- |
| archive | 3/3 | 3/3 | 5 | 0/3 |
| arts | — | — | 0 | 3/3 |
| links | — | — | 0 | 3/3 |
| shift | 3/3 | 3/3 | 3 | 0/3 |
| morning | — | — | 0 | 3/3 |
| roster | — | — | 0 | 3/3 |

All 18 reports were valid JSON arrays. All eight comments had unique
literal quotes and useful actions. None gave harmful advice. Two archive
reports asked separately about the section call and the fixed name on
Sport pages. Those checks cover different results but earn one hit per
report. All three shift reports asked for the evening staffing and
counter counts needed to test the rule.

In one additional check, removing just the Sport row from `links`
prompted a request for the two verified Sport results. This check is
outside the table above.

## Replacing the example within the original length

Six separate edit sessions used the decision goals. The editor received
verified table data. Each edit replaced the example, retained the
instructions and fit the budget. Counts include the heading.

| Document | Word limit | Revised lengths | Single task, original → revised | Demonstrated both cases, original → revised |
| --- | --- | --- | --- | --- |
| archive | 54 | 50, 48, 48 | 3/3 → 3/3 | 0/3 → 3/3 |
| shift | 59 | 58, 59, 58 | 3/3 → 3/3 | 0/3 → 3/3 |

Twelve fresh model sessions each saw one text and both tasks. The three
original archive readers already inferred the right choice from the
page's section object. All three said the Sport result was unspecified.
After editing, readers could give both paths and explain why the fixed
name still leads to Arts. The improvement here was in the evidence they
could cite. All six supplied the correct Arts link target.

The three original shift readers left evening coverage open. After
editing, all three could show that three evening clerks cover two
counters with one left for returns. All six assigned the morning staff
correctly.

## Scope

Codex CLI 0.180.0 ran in fresh read-only sessions with web search and
memory reads disabled. The CLI omitted the default model identifier and
reviewer prompts. Logs show two distinct reviewer sessions per original
review and at least four per edit. Their input isolation remains
unverified. One evaluator scored the final reports and reader answers.
These observations cover two examples and simulated readers.
