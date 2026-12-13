# Optional notice measurements

## Target rule, 24 gaps and 48 controls per row

| Rule | Lang | Exact | Useful | Joint | AgreedN | Controls | Alerts | Moves | Good | Unneeded | Harm | Pending |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LOD003 | en | 0 | 0 | 0 | 24 | 1 | 4 | 0 | 3 | 0 | 1 | 0 |
| LOD003 | ru | 0 | 0 | 0 | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| LOD002 | en | 1 | 1 | 1 | 24 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| LOD002 | ru | 1 | 1 | 1 | 24 | 0 | 2 | 0 | 1 | 0 | 1 | 0 |
| REF001 | en | 0 | 0 | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| REF001 | ru | 0 | 0 | 0 | 18 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| procedural | en | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| procedural | ru | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Useful recall percent and rates per 100 sentences, with paired 95% intervals

| Rule | Lang | Recall | All | Good | Unneeded | Harm |
|---|---|---|---|---|---|---|
| LOD003 | en | 0.00 [0.00, 0.00] | 1.11 [0.00, 2.22] | 0.83 [0.00, 1.67] | 0.00 [0.00, 0.00] | 0.28 [0.00, 0.83] |
| LOD003 | ru | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| LOD002 | en | 4.17 [0.00, 12.50] | 0.28 [0.00, 0.83] | 0.28 [0.00, 0.83] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| LOD002 | ru | 4.17 [0.00, 12.50] | 0.56 [0.00, 1.67] | 0.28 [0.00, 0.83] | 0.00 [0.00, 0.00] | 0.28 [0.00, 0.83] |
| REF001 | en | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| REF001 | ru | 0.00 [0.00, 0.00] | 0.28 [0.00, 0.83] | 0.28 [0.00, 0.83] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| procedural | en | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| procedural | ru | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |

## Added requests and measured worker totals

| Rule | Lang | Added | TotalUSD | AddedUSD | Seconds | AddedSec | AddedMsPerReading |
|---|---|---|---|---|---|---|---|
| LOD003 | en | 8 | 0.052222 | 0.000724 | 332.6 | 3.78 | 52.57 [0.00, 105.14] |
| LOD003 | ru | 0 | 0.058447 | 0 | 366.07 | 0 | 0.00 [0.00, 0.00] |
| LOD002 | en | 1 | 0.060954 | 9.2e-05 | 394.57 | 0.32 | 4.49 [0.00, 13.48] |
| LOD002 | ru | 2 | 0.061456 | 0.000192 | 387.31 | 0.86 | 12.00 [0.00, 36.01] |
| REF001 | en | 0 | 0.041574 | 0 | 227.76 | 0 | 0.00 [0.00, 0.00] |
| REF001 | ru | 2 | 0.050638 | 0.000187 | 294.22 | 0.84 | 11.72 [0.00, 23.44] |
| procedural | en | 0 | 0.045726 | 0 | 260.04 | 0 | 0.00 [0.00, 0.00] |
| procedural | ru | 0 | 0.053107 | 0 | 320.9 | 0 | 0.00 [0.00, 0.00] |

## Delivered label, including other target families and procedural passages

| Rule | Lang | Alerts | Moves | Good | Unneeded | Harm | Pending |
|---|---|---|---|---|---|---|---|
| LOD002 | en | 2 | 0 | 2 | 0 | 0 | 0 |
| LOD002 | ru | 3 | 0 | 2 | 0 | 1 | 0 |
| REF001 | en | 3 | 0 | 2 | 0 | 1 | 0 |

## Overlapping subsets

| Rule | Lang | Group | Readings | Alerts | Exact | Useful | Harm |
|---|---|---|---|---|---|---|---|
| LOD003 | en | one | 12 | 0 | 0 | 0 | 0 |
| LOD003 | en | two | 12 | 3 | 0 | 0 | 0 |
| LOD003 | en | early | 12 | 0 | 0 | 0 | 0 |
| LOD003 | en | intro | 12 | 1 | 0 | 0 | 1 |
| LOD003 | en | question | 12 | 0 | 0 | 0 | 0 |
| LOD003 | en | clean | 12 | 0 | 0 | 0 | 0 |
| LOD003 | en | run0 | 24 | 1 | 0 | 0 | 0 |
| LOD003 | en | run1 | 24 | 2 | 0 | 0 | 1 |
| LOD003 | en | run2 | 24 | 1 | 0 | 0 | 0 |
| LOD003 | ru | one | 12 | 0 | 0 | 0 | 0 |
| LOD003 | ru | two | 12 | 0 | 0 | 0 | 0 |
| LOD003 | ru | early | 12 | 0 | 0 | 0 | 0 |
| LOD003 | ru | intro | 12 | 0 | 0 | 0 | 0 |
| LOD003 | ru | question | 12 | 0 | 0 | 0 | 0 |
| LOD003 | ru | clean | 12 | 0 | 0 | 0 | 0 |
| LOD003 | ru | run0 | 24 | 0 | 0 | 0 | 0 |
| LOD003 | ru | run1 | 24 | 0 | 0 | 0 | 0 |
| LOD003 | ru | run2 | 24 | 0 | 0 | 0 | 0 |
| LOD002 | en | one | 12 | 0 | 0 | 0 | 0 |
| LOD002 | en | two | 12 | 1 | 1 | 1 | 0 |
| LOD002 | en | early | 12 | 0 | 0 | 0 | 0 |
| LOD002 | en | intro | 12 | 0 | 0 | 0 | 0 |
| LOD002 | en | question | 12 | 0 | 0 | 0 | 0 |
| LOD002 | en | clean | 12 | 0 | 0 | 0 | 0 |
| LOD002 | en | run0 | 24 | 0 | 0 | 0 | 0 |
| LOD002 | en | run1 | 24 | 0 | 0 | 0 | 0 |
| LOD002 | en | run2 | 24 | 1 | 1 | 1 | 0 |
| LOD002 | ru | one | 12 | 0 | 0 | 0 | 0 |
| LOD002 | ru | two | 12 | 2 | 1 | 1 | 1 |
| LOD002 | ru | early | 12 | 0 | 0 | 0 | 0 |
| LOD002 | ru | intro | 12 | 0 | 0 | 0 | 0 |
| LOD002 | ru | question | 12 | 0 | 0 | 0 | 0 |
| LOD002 | ru | clean | 12 | 0 | 0 | 0 | 0 |
| LOD002 | ru | run0 | 24 | 0 | 0 | 0 | 0 |
| LOD002 | ru | run1 | 24 | 1 | 1 | 1 | 0 |
| LOD002 | ru | run2 | 24 | 1 | 0 | 0 | 1 |
| REF001 | en | one | 12 | 0 | 0 | 0 | 0 |
| REF001 | en | two | 12 | 0 | 0 | 0 | 0 |
| REF001 | en | early | 12 | 0 | 0 | 0 | 0 |
| REF001 | en | intro | 12 | 0 | 0 | 0 | 0 |
| REF001 | en | question | 12 | 0 | 0 | 0 | 0 |
| REF001 | en | clean | 12 | 0 | 0 | 0 | 0 |
| REF001 | en | run0 | 24 | 0 | 0 | 0 | 0 |
| REF001 | en | run1 | 24 | 0 | 0 | 0 | 0 |
| REF001 | en | run2 | 24 | 0 | 0 | 0 | 0 |
| REF001 | ru | one | 12 | 0 | 0 | 0 | 0 |
| REF001 | ru | two | 12 | 1 | 0 | 0 | 0 |
| REF001 | ru | early | 12 | 0 | 0 | 0 | 0 |
| REF001 | ru | intro | 12 | 0 | 0 | 0 | 0 |
| REF001 | ru | question | 12 | 0 | 0 | 0 | 0 |
| REF001 | ru | clean | 12 | 0 | 0 | 0 | 0 |
| REF001 | ru | run0 | 24 | 0 | 0 | 0 | 0 |
| REF001 | ru | run1 | 24 | 0 | 0 | 0 | 0 |
| REF001 | ru | run2 | 24 | 1 | 0 | 0 | 0 |
| procedural | en | one | 12 | 0 | 0 | 0 | 0 |
| procedural | en | two | 12 | 0 | 0 | 0 | 0 |
| procedural | en | early | 12 | 0 | 0 | 0 | 0 |
| procedural | en | intro | 12 | 0 | 0 | 0 | 0 |
| procedural | en | question | 12 | 0 | 0 | 0 | 0 |
| procedural | en | clean | 12 | 0 | 0 | 0 | 0 |
| procedural | en | run0 | 24 | 0 | 0 | 0 | 0 |
| procedural | en | run1 | 24 | 0 | 0 | 0 | 0 |
| procedural | en | run2 | 24 | 0 | 0 | 0 | 0 |
| procedural | ru | one | 12 | 0 | 0 | 0 | 0 |
| procedural | ru | two | 12 | 0 | 0 | 0 | 0 |
| procedural | ru | early | 12 | 0 | 0 | 0 | 0 |
| procedural | ru | intro | 12 | 0 | 0 | 0 | 0 |
| procedural | ru | question | 12 | 0 | 0 | 0 | 0 |
| procedural | ru | clean | 12 | 0 | 0 | 0 | 0 |
| procedural | ru | run0 | 24 | 0 | 0 | 0 | 0 |
| procedural | ru | run1 | 24 | 0 | 0 | 0 | 0 |
| procedural | ru | run2 | 24 | 0 | 0 | 0 | 0 |

Cases with unanimous exact presence or absence 190 of 192
