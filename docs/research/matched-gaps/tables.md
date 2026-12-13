# Matched readings by rule

Sections group readings by the topic key. All metrics except exact rule
matches and the explicit label breakdown include other warning labels.
The label breakdown was requested after seeing results. It counts each label
once per reading for primary lines and controls. A reading can have multiple
labels. Its four judgment columns count individual votes agreed by both
judges or open disagreements, before the main scorer caps duplicate credit.

These are repeated readings. Only eight topics per rule are independent.
Primary counts use one designated reader per topic per run. EN and RU exclude
conjectures. Sensitivity also excludes the two disputed English LOD002 topics.
A dash means no denominator. Control alerts measure departures from expected
silence. They require review before being called harmful. Useful hits require
a reviewed repair at the keyed line. Exact rule matching is a separate test.

Each range assigns unresolved target repairs first zero then one credit per
reading. For paired differences the lower case favors CLI, the upper case
favors its comparator. Intervals and sign tests conditional on either extreme
are sensitivity analyses. They cannot resolve a disagreement. Helpful share
uses judged findings only. SD uses three passes. First rank and cost per hit
use confirmed target repairs. Cost ignores cache discounts.

### LOD002 topics by emitted label (exploratory)

| Arm | Label | Primary line | Control readings | Findings | Useful | Other | Open | Harm |
|---|---|---|---|---|---|---|---|---|
| cli | LOD002 | 23/24 | 3/336 | 137 | 52 | 3 | 23 | 59 |
| cli | LOD003 | 0/24 | 0/336 | 12 | 4 | 1 | 3 | 4 |
| cli | RED001 | 0/24 | 57/336 | 91 | 0 | 0 | 20 | 71 |
| cli | REF001 | 0/24 | 1/336 | 1 | 0 | 0 | 1 | 0 |
| gpt-6-astra | LOD002 | 23/24 | 35/336 | 190 | 106 | 1 | 80 | 3 |
| gpt-6-astra | LOD003 | 0/24 | 0/336 | 15 | 14 | 0 | 1 | 0 |
| gpt-6-astra | OTHER | 0/24 | 5/336 | 13 | 6 | 0 | 7 | 0 |
| gpt-6-luna | LOD002 | 20/24 | 49/336 | 210 | 67 | 16 | 66 | 61 |
| gpt-6-luna | LOD003 | 0/24 | 7/336 | 16 | 6 | 1 | 8 | 1 |
| gpt-6-luna | OTHER | 0/24 | 51/336 | 92 | 2 | 8 | 71 | 11 |

### LOD002 primary gain over CLI in percentage points

| Arm | Assumption | EN | RU | Overall | Paired 95% | W/T/L | Sign p |
|---|---|---|---|---|---|---|---|
| gpt-6-astra | lower | 25.0 | 41.7 | 33.3 | 16.7 to 54.2 | 5/3/0 | 0.0625 |
| gpt-6-astra | upper | 25.0 | 100.0 | 62.5 | 50.0 to 75.0 | 6/2/0 | 0.03125 |
| gpt-6-luna | lower | -16.7 | 8.3 | -4.2 | -12.5 to 8.3 | 1/5/2 | 1 |
| gpt-6-luna | upper | -8.3 | 41.7 | 16.7 | 0.0 to 29.2 | 3/4/1 | 0.625 |

### LOD002 reading counts over three runs

| Arm | Slice | Useful hits | Exact rule | Silent misses | Alerts on controls | On expert controls |
|---|---|---|---|---|---|---|
| cli | primary | 8–10/24 | 23/24 | 0 | — | — |
| cli | en | 33–34/72 | 44/72 | 27 | 15/168 | 8/84 |
| cli | ru | 5–14/72 | 45/72 | 22 | 46/168 | 21/84 |
| cli | missing | 19–24/48 | 44/48 | 3 | 6/48 | 4/24 |
| cli | early | — | — | 0 | 17/96 | 9/48 |
| cli | irrelevant | 19–24/48 | 45/48 | 3 | 9/48 | 4/24 |
| cli | late | 0/48 | 0/48 | 43 | 3/48 | 2/24 |
| cli | preview | — | — | 0 | 26/96 | 10/48 |
| cli | guess | 13–20/48 | 35/48 | 12 | — | — |
| cli | certain | 38–48/144 | 89/144 | 49 | 61/336 | 29/168 |
| cli | sensitivity | 27–37/108 | 68/108 | 35 | 55/252 | 27/126 |
| gpt-6-astra | primary | 18–23/24 | 23/24 | 0 | — | — |
| gpt-6-astra | en | 33–50/72 | 50/72 | 18 | 38/168 | 20/84 |
| gpt-6-astra | ru | 35–48/72 | 48/72 | 24 | 2/168 | 1/84 |
| gpt-6-astra | missing | 36–44/48 | 44/48 | 0 | 3/48 | 2/24 |
| gpt-6-astra | early | — | — | 0 | 14/96 | 7/48 |
| gpt-6-astra | irrelevant | 32–48/48 | 48/48 | 0 | 6/48 | 3/24 |
| gpt-6-astra | late | 0–6/48 | 6/48 | 42 | 5/48 | 3/24 |
| gpt-6-astra | preview | — | — | 0 | 12/96 | 6/48 |
| gpt-6-astra | guess | 34–46/48 | 47/48 | 0 | — | — |
| gpt-6-astra | certain | 68–98/144 | 98/144 | 42 | 40/336 | 21/168 |
| gpt-6-astra | sensitivity | 53–72/108 | 72/108 | 36 | 2/252 | 1/126 |
| gpt-6-luna | primary | 9–12/24 | 20/24 | 1 | — | — |
| gpt-6-luna | en | 33–39/72 | 50/72 | 10 | 29/168 | 17/84 |
| gpt-6-luna | ru | 16–24/72 | 46/72 | 21 | 70/168 | 29/84 |
| gpt-6-luna | missing | 20–25/48 | 41/48 | 2 | 15/48 | 6/24 |
| gpt-6-luna | early | — | — | 0 | 28/96 | 14/48 |
| gpt-6-luna | irrelevant | 20–28/48 | 43/48 | 2 | 17/48 | 10/24 |
| gpt-6-luna | late | 9–10/48 | 12/48 | 27 | 10/48 | 3/24 |
| gpt-6-luna | preview | — | — | 0 | 29/96 | 13/48 |
| gpt-6-luna | guess | 18–28/48 | 44/48 | 3 | — | — |
| gpt-6-luna | certain | 49–63/144 | 96/144 | 31 | 99/336 | 46/168 |
| gpt-6-luna | sensitivity | 34–46/108 | 70/108 | 25 | 89/252 | 38/126 |

### LOD002 action review across all variants

| Arm | Run | Primary | Emitted | Reviewed topics | Useful/judged | Unresolved | Harm | Dissent on harm | Groups pass/fail/open |
|---|---|---|---|---|---|---|---|---|---|
| cli | 1 | 3–4/8 | 87 | 8 | 21/71 | 16 | 49 | 1 | 0/8/0 |
| cli | 2 | 2/8 | 77 | 8 | 16/61 | 16 | 44 | 4 | 0/8/0 |
| cli | 3 | 3–4/8 | 77 | 8 | 19/62 | 15 | 41 | 4 | 0/8/0 |
| gpt-6-astra | 1 | 7–8/8 | 74 | 8 | 44/45 | 29 | 0 | 0 | 0/8/0 |
| gpt-6-astra | 2 | 6–7/8 | 73 | 8 | 41/44 | 29 | 3 | 2 | 0/8/0 |
| gpt-6-astra | 3 | 5–8/8 | 71 | 8 | 41/41 | 30 | 0 | 2 | 0/8/0 |
| gpt-6-luna | 1 | 4/8 | 102 | 8 | 27/63 | 39 | 24 | 4 | 0/8/0 |
| gpt-6-luna | 2 | 1–3/8 | 108 | 8 | 20/51 | 57 | 26 | 6 | 0/8/0 |
| gpt-6-luna | 3 | 4–5/8 | 108 | 8 | 28/59 | 49 | 23 | 6 | 0/8/0 |

### LOD002 stability and resource use

| Arm | Primary SD low/high (pp) | Stable/ever | Mean s | USD upper | USD per confirmed hit | First rank one | Prior harms |
|---|---|---|---|---|---|---|---|
| cli | 7.2 / 14.4 | 56/106 | 5.91 | 0.5529 | 0.0108 | 38/51 | 2 |
| gpt-6-astra | 12.5 / 7.2 | 63/82 | 3.36 | 4.4681 | 0.0438 | 94/102 | 0 |
| gpt-6-luna | 21.7 / 12.5 | 53/174 | 2.15 | 0.0809 | 0.0012 | 59/67 | 0 |

### LOD003 topics by emitted label (exploratory)

| Arm | Label | Primary line | Control readings | Findings | Useful | Other | Open | Harm |
|---|---|---|---|---|---|---|---|---|
| cli | LOD002 | 4/24 | 1/336 | 43 | 8 | 3 | 15 | 17 |
| cli | LOD003 | 4/24 | 1/336 | 28 | 19 | 1 | 1 | 7 |
| cli | RED001 | 0/24 | 5/336 | 5 | 0 | 0 | 5 | 0 |
| cli | REF001 | 5/24 | 8/336 | 37 | 15 | 9 | 5 | 8 |
| gpt-6-astra | LOD002 | 3/24 | 70/336 | 136 | 22 | 4 | 110 | 0 |
| gpt-6-astra | LOD003 | 23/24 | 0/336 | 118 | 117 | 0 | 1 | 0 |
| gpt-6-astra | OTHER | 1/24 | 0/336 | 62 | 22 | 1 | 39 | 0 |
| gpt-6-luna | LOD002 | 4/24 | 90/336 | 172 | 16 | 27 | 89 | 40 |
| gpt-6-luna | LOD003 | 10/24 | 13/336 | 85 | 55 | 5 | 6 | 19 |
| gpt-6-luna | OTHER | 5/24 | 9/336 | 77 | 30 | 7 | 39 | 1 |

### LOD003 primary gain over CLI in percentage points

| Arm | Assumption | EN | RU | Overall | Paired 95% | W/T/L | Sign p |
|---|---|---|---|---|---|---|---|
| gpt-6-astra | lower | 41.7 | 91.7 | 66.7 | 50.0 to 79.2 | 7/1/0 | 0.01562 |
| gpt-6-astra | upper | 50.0 | 100.0 | 75.0 | 58.3 to 91.7 | 7/1/0 | 0.01562 |
| gpt-6-luna | lower | -8.3 | 33.3 | 12.5 | -12.5 to 37.5 | 5/1/2 | 0.4531 |
| gpt-6-luna | upper | 16.7 | 58.3 | 37.5 | 8.3 to 70.8 | 5/1/2 | 0.4531 |

### LOD003 reading counts over three runs

| Arm | Slice | Useful hits | Exact rule | Silent misses | Alerts on controls | On expert controls |
|---|---|---|---|---|---|---|
| cli | primary | 6–8/24 | 4/24 | 8 | — | — |
| cli | en | 24–25/72 | 16/72 | 35 | 8/168 | 3/84 |
| cli | ru | 8–10/72 | 6/72 | 43 | 7/168 | 0/84 |
| cli | missing | 17–19/48 | 10/48 | 17 | 0/48 | 0/24 |
| cli | early | — | — | 0 | 7/96 | 3/48 |
| cli | irrelevant | 15–16/48 | 12/48 | 19 | 3/48 | 0/24 |
| cli | late | 0/48 | 0/48 | 42 | 2/48 | 0/24 |
| cli | preview | — | — | 0 | 3/96 | 0/48 |
| cli | guess | 8–10/48 | 4/48 | 20 | — | — |
| cli | certain | 32–35/144 | 22/144 | 78 | 15/336 | 3/168 |
| cli | sensitivity | 32–35/144 | 22/144 | 78 | 15/336 | 3/168 |
| gpt-6-astra | primary | 24/24 | 23/24 | 0 | — | — |
| gpt-6-astra | en | 52–53/72 | 48/72 | 18 | 28/168 | 10/84 |
| gpt-6-astra | ru | 45–54/72 | 43/72 | 18 | 42/168 | 19/84 |
| gpt-6-astra | missing | 48/48 | 45/48 | 0 | 11/48 | 5/24 |
| gpt-6-astra | early | — | — | 0 | 24/96 | 9/48 |
| gpt-6-astra | irrelevant | 45–48/48 | 46/48 | 0 | 12/48 | 6/24 |
| gpt-6-astra | late | 4–11/48 | 0/48 | 36 | 7/48 | 2/24 |
| gpt-6-astra | preview | — | — | 0 | 16/96 | 7/48 |
| gpt-6-astra | guess | 6–12/48 | 1/48 | 0 | — | — |
| gpt-6-astra | certain | 97–107/144 | 91/144 | 36 | 70/336 | 29/168 |
| gpt-6-astra | sensitivity | 97–107/144 | 91/144 | 36 | 70/336 | 29/168 |
| gpt-6-luna | primary | 11–15/24 | 10/24 | 4 | — | — |
| gpt-6-luna | en | 35–42/72 | 37/72 | 16 | 62/168 | 28/84 |
| gpt-6-luna | ru | 21–29/72 | 15/72 | 22 | 50/168 | 26/84 |
| gpt-6-luna | missing | 24–30/48 | 22/48 | 5 | 22/48 | 9/24 |
| gpt-6-luna | early | — | — | 0 | 35/96 | 17/48 |
| gpt-6-luna | irrelevant | 25–30/48 | 25/48 | 1 | 16/48 | 7/24 |
| gpt-6-luna | late | 7–11/48 | 5/48 | 32 | 11/48 | 7/24 |
| gpt-6-luna | preview | — | — | 0 | 28/96 | 14/48 |
| gpt-6-luna | guess | 1–6/48 | 0/48 | 1 | — | — |
| gpt-6-luna | certain | 56–71/144 | 52/144 | 38 | 112/336 | 54/168 |
| gpt-6-luna | sensitivity | 56–71/144 | 52/144 | 38 | 112/336 | 54/168 |

### LOD003 action review across all variants

| Arm | Run | Primary | Emitted | Reviewed topics | Useful/judged | Unresolved | Harm | Dissent on harm | Groups pass/fail/open |
|---|---|---|---|---|---|---|---|---|---|
| cli | 1 | 2–3/8 | 32 | 7 | 13/26 | 6 | 9 | 1 | 0/8/0 |
| cli | 2 | 2–3/8 | 37 | 8 | 14/25 | 12 | 7 | 2 | 0/8/0 |
| cli | 3 | 2/8 | 44 | 8 | 15/36 | 8 | 16 | 2 | 0/8/0 |
| gpt-6-astra | 1 | 8/8 | 106 | 8 | 54/56 | 50 | 0 | 2 | 0/8/0 |
| gpt-6-astra | 2 | 8/8 | 102 | 8 | 54/55 | 47 | 0 | 1 | 0/8/0 |
| gpt-6-astra | 3 | 8/8 | 108 | 8 | 53/55 | 53 | 0 | 3 | 0/8/0 |
| gpt-6-luna | 1 | 2–4/8 | 110 | 8 | 33/63 | 47 | 16 | 5 | 0/8/0 |
| gpt-6-luna | 2 | 4–6/8 | 111 | 8 | 32/67 | 44 | 22 | 5 | 0/8/0 |
| gpt-6-luna | 3 | 5/8 | 113 | 8 | 35/70 | 43 | 22 | 3 | 0/8/0 |

### LOD003 stability and resource use

| Arm | Primary SD low/high (pp) | Stable/ever | Mean s | USD upper | USD per confirmed hit | First rank one | Prior harms |
|---|---|---|---|---|---|---|---|
| cli | 0.0 / 7.2 | 10/73 | 5.69 | 0.5286 | 0.0132 | 40/40 | 0 |
| gpt-6-astra | 0.0 / 0.0 | 81/131 | 3.91 | 5.1892 | 0.0504 | 89/103 | 0 |
| gpt-6-luna | 19.1 / 12.5 | 53/188 | 2.35 | 0.0907 | 0.0016 | 50/57 | 2 |
