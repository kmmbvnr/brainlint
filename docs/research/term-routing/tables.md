# Access to term advice

Each family has 24 positives, 24 supplied and 24 informed readings.
Lines counts all 216 lines in the family. Access counts target lines
on positives. Hit and control alerts use the exact label at line three.
Good and Upper are useful recall numerators under confirmed and inclusive
assignments. Stable counts unanimous hit presence or absence. Actions
and harms include all delivered labels. Simulated screens have no
observed runtime. Real elapsed seconds sum worker times.

## standard

| Route | Lines | Access | Hit | Good | Upper | Supplied | Informed | Term | Actions | Harm | Minority | Pending | Invented | Needless | Disputed request | Stable of 24 | Failed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | 56 | 12 | 7 | 4 | 7 | 0 | 0 | 11 | 18 | 0 | 0 | 11 | 0 | 0 | 0 | 21 | 0 |
| gpt-6-luna | 216 | 24 | 24 | 21 | 21 | 0 | 3 | 44 | 44 | 2 | 1 | 13 | 0 | 0 | 0 | 24 | 0 |
| gpt-6-astra | 216 | 24 | 24 | 24 | 24 | 0 | 0 | 38 | 38 | 0 | 0 | 11 | 0 | 0 | 0 | 24 | 0 |
| screen70 | 56 | 12 | 12 | 12 | 12 | 0 | 0 | 19 | 19 | 0 | 0 | 4 | 0 | 0 | 0 | 24 | 0 |
| screen50 | 59 | 15 | 15 | 15 | 15 | 0 | 0 | 22 | 22 | 0 | 0 | 4 | 0 | 0 | 0 | 24 | 0 |

### Mean rank and resource totals, then consensus-only sensitivity

| Arm | First | Earlier harm | USD | Seconds | Positives | Good | Upper | Controls | Alerts |
|---|---|---|---|---|---|---|---|---|---|
| cli | 1.25 | 0 | 0.03556 | 240.56 | 24 | 4 | 7 | 42 | 0 |
| gpt-6-luna | 1.05 | 0 | 0.00927 | 172.95 | 24 | 21 | 21 | 42 | 3 |
| gpt-6-astra | 1.17 | 0 | 0.56316 | 277.18 | 24 | 24 | 24 | 42 | 0 |
| screen70 | 1.0 | 0 | — | — | 24 | 12 | 12 | 42 | 0 |
| screen50 | 1.07 | 0 | — | — | 24 | 15 | 15 | 42 | 0 |

### Mask minus direct Astra, percentage points

| Mask | Endpoint | Mean | Low | High | Higher | Equal | Lower | Sign p |
|---|---|---|---|---|---|---|---|---|
| screen70 | lines | -74.1 | -86.1 | -61.1 | 0 | 0 | 8 | 0.0078125 |
| screen70 | good | -50.0 | -87.5 | -12.5 | 0 | 4 | 4 | 0.125 |
| screen70 | upper | -50.0 | -87.5 | -12.5 | 0 | 4 | 4 | 0.125 |
| screen50 | lines | -72.7 | -84.7 | -58.3 | 0 | 0 | 8 | 0.0078125 |
| screen50 | good | -37.5 | -75.0 | -12.5 | 0 | 5 | 3 | 0.25 |
| screen50 | upper | -37.5 | -75.0 | -12.5 | 0 | 5 | 3 | 0.25 |

### Overlapping subsets

| Arm | Subset | N | Access | Hit | Good | Upper | Supplied | Informed | Harm |
|---|---|---|---|---|---|---|---|---|---|
| cli | en | 12 | 6 | 5 | 2 | 5 | 0 | 0 | 0 |
| cli | ru | 12 | 6 | 2 | 2 | 2 | 0 | 0 | 0 |
| cli | run0 | 8 | 4 | 1 | 0 | 1 | 0 | 0 | 0 |
| cli | run1 | 8 | 4 | 3 | 2 | 3 | 0 | 0 | 0 |
| cli | run2 | 8 | 4 | 3 | 2 | 3 | 0 | 0 | 0 |
| gpt-6-luna | en | 12 | 12 | 12 | 9 | 9 | 0 | 3 | 0 |
| gpt-6-luna | ru | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 2 |
| gpt-6-luna | run0 | 8 | 8 | 8 | 7 | 7 | 0 | 1 | 0 |
| gpt-6-luna | run1 | 8 | 8 | 8 | 7 | 7 | 0 | 1 | 1 |
| gpt-6-luna | run2 | 8 | 8 | 8 | 7 | 7 | 0 | 1 | 1 |
| gpt-6-astra | en | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 0 |
| gpt-6-astra | ru | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 0 |
| gpt-6-astra | run0 | 8 | 8 | 8 | 8 | 8 | 0 | 0 | 0 |
| gpt-6-astra | run1 | 8 | 8 | 8 | 8 | 8 | 0 | 0 | 0 |
| gpt-6-astra | run2 | 8 | 8 | 8 | 8 | 8 | 0 | 0 | 0 |
| screen70 | en | 12 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen70 | ru | 12 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen70 | run0 | 8 | 4 | 4 | 4 | 4 | 0 | 0 | 0 |
| screen70 | run1 | 8 | 4 | 4 | 4 | 4 | 0 | 0 | 0 |
| screen70 | run2 | 8 | 4 | 4 | 4 | 4 | 0 | 0 | 0 |
| screen50 | en | 12 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen50 | ru | 12 | 9 | 9 | 9 | 9 | 0 | 0 | 0 |
| screen50 | run0 | 8 | 5 | 5 | 5 | 5 | 0 | 0 | 0 |
| screen50 | run1 | 8 | 5 | 5 | 5 | 5 | 0 | 0 | 0 |
| screen50 | run2 | 8 | 5 | 5 | 5 | 5 | 0 | 0 | 0 |

## local

| Route | Lines | Access | Hit | Good | Upper | Supplied | Informed | Term | Actions | Harm | Minority | Pending | Invented | Needless | Disputed request | Stable of 24 | Failed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | 66 | 15 | 9 | 8 | 8 | 0 | 0 | 11 | 15 | 3 | 0 | 0 | 3 | 0 | 2 | 24 | 0 |
| gpt-6-luna | 216 | 24 | 21 | 20 | 21 | 0 | 1 | 31 | 31 | 1 | 0 | 4 | 0 | 6 | 3 | 21 | 0 |
| gpt-6-astra | 216 | 24 | 21 | 21 | 21 | 0 | 0 | 22 | 22 | 0 | 0 | 1 | 0 | 0 | 0 | 24 | 0 |
| screen70 | 66 | 15 | 15 | 15 | 15 | 0 | 0 | 15 | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 0 |
| screen50 | 72 | 18 | 18 | 18 | 18 | 0 | 0 | 18 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 0 |

### Mean rank and resource totals, then consensus-only sensitivity

| Arm | First | Earlier harm | USD | Seconds | Positives | Good | Upper | Controls | Alerts |
|---|---|---|---|---|---|---|---|---|---|
| cli | 1.0 | 0 | 0.03319 | 235.31 | 21 | 8 | 8 | 42 | 0 |
| gpt-6-luna | 1.0 | 0 | 0.0066 | 138.1 | 21 | 20 | 20 | 42 | 1 |
| gpt-6-astra | 1.0 | 0 | 0.38782 | 211.48 | 21 | 21 | 21 | 42 | 0 |
| screen70 | 1.0 | 0 | — | — | 21 | 15 | 15 | 42 | 0 |
| screen50 | 1.0 | 0 | — | — | 21 | 18 | 18 | 42 | 0 |

### Mask minus direct Astra, percentage points

| Mask | Endpoint | Mean | Low | High | Higher | Equal | Lower | Sign p |
|---|---|---|---|---|---|---|---|---|
| screen70 | lines | -69.4 | -81.9 | -59.7 | 0 | 0 | 8 | 0.0078125 |
| screen70 | good | -25.0 | -62.5 | 0.0 | 0 | 6 | 2 | 0.5 |
| screen70 | upper | -25.0 | -62.5 | 0.0 | 0 | 6 | 2 | 0.5 |
| screen50 | lines | -66.7 | -79.2 | -55.6 | 0 | 0 | 8 | 0.0078125 |
| screen50 | good | -12.5 | -37.5 | 0.0 | 0 | 7 | 1 | 1 |
| screen50 | upper | -12.5 | -37.5 | 0.0 | 0 | 7 | 1 | 1 |

### Overlapping subsets

| Arm | Subset | N | Access | Hit | Good | Upper | Supplied | Informed | Harm |
|---|---|---|---|---|---|---|---|---|---|
| cli | en | 12 | 9 | 3 | 2 | 2 | 0 | 0 | 3 |
| cli | ru | 12 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| cli | run0 | 8 | 5 | 3 | 2 | 2 | 0 | 0 | 2 |
| cli | run1 | 8 | 5 | 3 | 3 | 3 | 0 | 0 | 0 |
| cli | run2 | 8 | 5 | 3 | 3 | 3 | 0 | 0 | 1 |
| gpt-6-luna | en | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 1 |
| gpt-6-luna | ru | 12 | 12 | 9 | 8 | 9 | 0 | 1 | 0 |
| gpt-6-luna | run0 | 8 | 8 | 7 | 6 | 7 | 0 | 0 | 0 |
| gpt-6-luna | run1 | 8 | 8 | 7 | 7 | 7 | 0 | 1 | 1 |
| gpt-6-luna | run2 | 8 | 8 | 7 | 7 | 7 | 0 | 0 | 0 |
| gpt-6-astra | en | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 0 |
| gpt-6-astra | ru | 12 | 12 | 9 | 9 | 9 | 0 | 0 | 0 |
| gpt-6-astra | run0 | 8 | 8 | 7 | 7 | 7 | 0 | 0 | 0 |
| gpt-6-astra | run1 | 8 | 8 | 7 | 7 | 7 | 0 | 0 | 0 |
| gpt-6-astra | run2 | 8 | 8 | 7 | 7 | 7 | 0 | 0 | 0 |
| screen70 | en | 12 | 9 | 9 | 9 | 9 | 0 | 0 | 0 |
| screen70 | ru | 12 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen70 | run0 | 8 | 5 | 5 | 5 | 5 | 0 | 0 | 0 |
| screen70 | run1 | 8 | 5 | 5 | 5 | 5 | 0 | 0 | 0 |
| screen70 | run2 | 8 | 5 | 5 | 5 | 5 | 0 | 0 | 0 |
| screen50 | en | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 0 |
| screen50 | ru | 12 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen50 | run0 | 8 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen50 | run1 | 8 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
| screen50 | run2 | 8 | 6 | 6 | 6 | 6 | 0 | 0 | 0 |
