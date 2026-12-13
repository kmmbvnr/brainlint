# Rule scope comparison

Hit means exact line and label on a positive. Good requires both judges
to endorse the edit. Upper includes unsettled exact hits. Clear and prior
count readings with the tested label anywhere. Each denominator is 24.
Other counts proposals carrying a different label. Stable includes
3/3 silence. Rank averages first confirmed successes. Harm and pending
include every label. Time is summed worker seconds.

## MIS001

| Arm | Hit | Good | Upper | Clear | Prior | All | Other | Precision | Harm | Minority | Pending | Rank | Earlier harm | Stable of 24 | Failed | USD | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | 4 | 2 | 2 | 0 | 0 | 4 | 0 | 0.5 | 2 | 0 | 0 | 1.0 | 0 | 21 | 0 | 0.02789 | 199.2 |
| luna-joint | 22 | 5 | 9 | 1 | 0 | 24 | 1 | 0.208 | 13 | 0 | 4 | 1.0 | 0 | 22 | 0 | 0.00611 | 141.6 |
| luna-split | 24 | 5 | 7 | 1 | 0 | 34 | 9 | 0.147 | 16 | 0 | 4 | 1.0 | 0 | 24 | 0 | 0.00999 | 299.2 |
| astra-joint | 21 | 14 | 15 | 0 | 0 | 21 | 0 | 0.667 | 6 | 0 | 1 | 1.0 | 0 | 24 | 0 | 0.48397 | 221.1 |
| astra-split | 23 | 11 | 12 | 0 | 0 | 23 | 0 | 0.478 | 11 | 1 | 1 | 1.0 | 0 | 23 | 0 | 0.68664 | 420.8 |

### Split minus joint, percentage points

| Model | Scenario | Mean | Low | High | Wins | Ties | Losses | Sign p |
|---|---|---|---|---|---|---|---|---|
| luna | target | 8.3 | 0.0 | 20.8 | 2 | 6 | 0 | 0.5 |
| luna | useful | -16.7 | -33.3 | 4.2 | 1 | 3 | 4 | 0.375 |
| luna | possible | 8.3 | -16.7 | 33.3 | 4 | 2 | 2 | 0.6875 |
| astra | target | 8.3 | 0.0 | 25.0 | 1 | 7 | 0 | 1 |
| astra | useful | -16.7 | -33.3 | 0.0 | 1 | 3 | 4 | 0.375 |
| astra | possible | -8.3 | -29.2 | 12.5 | 2 | 2 | 4 | 0.6875 |

### Overlapping subsets

| Arm | Subset | N | Hit | Good | Upper | Controls | Alerts | Harm |
|---|---|---|---|---|---|---|---|---|
| cli | en | 12 | 1 | 0 | 0 | 24 | 0 | 1 |
| cli | ru | 12 | 3 | 2 | 2 | 24 | 0 | 1 |
| cli | settled | 24 | 4 | 2 | 2 | 45 | 0 | 2 |
| cli | run0 | 8 | 2 | 1 | 1 | 16 | 0 | 1 |
| cli | run1 | 8 | 1 | 0 | 0 | 16 | 0 | 1 |
| cli | run2 | 8 | 1 | 1 | 1 | 16 | 0 | 0 |
| luna-joint | en | 12 | 11 | 5 | 6 | 24 | 0 | 5 |
| luna-joint | ru | 12 | 11 | 0 | 3 | 24 | 1 | 8 |
| luna-joint | settled | 24 | 22 | 5 | 9 | 45 | 1 | 13 |
| luna-joint | run0 | 8 | 7 | 2 | 4 | 16 | 1 | 4 |
| luna-joint | run1 | 8 | 7 | 1 | 2 | 16 | 0 | 4 |
| luna-joint | run2 | 8 | 8 | 2 | 3 | 16 | 0 | 5 |
| luna-split | en | 12 | 12 | 3 | 4 | 24 | 1 | 9 |
| luna-split | ru | 12 | 12 | 2 | 3 | 24 | 0 | 7 |
| luna-split | settled | 24 | 24 | 5 | 7 | 45 | 1 | 16 |
| luna-split | run0 | 8 | 8 | 3 | 3 | 16 | 1 | 5 |
| luna-split | run1 | 8 | 8 | 1 | 1 | 16 | 0 | 6 |
| luna-split | run2 | 8 | 8 | 1 | 3 | 16 | 0 | 5 |
| astra-joint | en | 12 | 12 | 7 | 7 | 24 | 0 | 5 |
| astra-joint | ru | 12 | 9 | 7 | 8 | 24 | 0 | 1 |
| astra-joint | settled | 24 | 21 | 14 | 15 | 45 | 0 | 6 |
| astra-joint | run0 | 8 | 7 | 5 | 5 | 16 | 0 | 2 |
| astra-joint | run1 | 8 | 7 | 3 | 4 | 16 | 0 | 3 |
| astra-joint | run2 | 8 | 7 | 6 | 6 | 16 | 0 | 1 |
| astra-split | en | 12 | 12 | 3 | 3 | 24 | 0 | 9 |
| astra-split | ru | 12 | 11 | 8 | 9 | 24 | 0 | 2 |
| astra-split | settled | 24 | 23 | 11 | 12 | 45 | 0 | 11 |
| astra-split | run0 | 8 | 7 | 4 | 4 | 16 | 0 | 3 |
| astra-split | run1 | 8 | 8 | 5 | 5 | 16 | 0 | 3 |
| astra-split | run2 | 8 | 8 | 2 | 3 | 16 | 0 | 5 |

## REF001

| Arm | Hit | Good | Upper | Clear | Prior | All | Other | Precision | Harm | Minority | Pending | Rank | Earlier harm | Stable of 24 | Failed | USD | Seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | 20 | 8 | 11 | 0 | 0 | 28 | 8 | 0.286 | 13 | 0 | 6 | 1.0 | 0 | 23 | 0 | 0.02497 | 212.5 |
| luna-joint | 21 | 18 | 21 | 1 | 3 | 25 | 0 | 0.72 | 0 | 0 | 6 | 1.0 | 0 | 21 | 0 | 0.00554 | 138.0 |
| luna-split | 19 | 10 | 16 | 0 | 10 | 29 | 0 | 0.345 | 2 | 0 | 6 | 1.0 | 0 | 18 | 0 | 0.00751 | 253.0 |
| astra-joint | 24 | 18 | 24 | 5 | 0 | 29 | 0 | 0.621 | 0 | 0 | 11 | 1.0 | 0 | 23 | 0 | 0.40681 | 200.8 |
| astra-split | 24 | 18 | 24 | 5 | 0 | 29 | 0 | 0.621 | 0 | 0 | 11 | 1.0 | 0 | 24 | 0 | 0.64147 | 387.8 |

### Split minus joint, percentage points

| Model | Scenario | Mean | Low | High | Wins | Ties | Losses | Sign p |
|---|---|---|---|---|---|---|---|---|
| luna | target | -8.3 | -37.5 | 25.0 | 1 | 4 | 3 | 0.625 |
| luna | useful | -45.8 | -70.8 | -20.8 | 0 | 2 | 6 | 0.03125 |
| luna | possible | -8.3 | -37.5 | 20.8 | 2 | 1 | 5 | 0.453125 |
| astra | target | 0 | 0.0 | 0.0 | 0 | 8 | 0 | 1 |
| astra | useful | -25.0 | -50.0 | 0.0 | 0 | 6 | 2 | 0.5 |
| astra | possible | 25.0 | 0.0 | 50.0 | 2 | 6 | 0 | 0.5 |

### Overlapping subsets

| Arm | Subset | N | Hit | Good | Upper | Controls | Alerts | Harm |
|---|---|---|---|---|---|---|---|---|
| cli | en | 12 | 9 | 4 | 7 | 24 | 0 | 2 |
| cli | ru | 12 | 11 | 4 | 4 | 24 | 0 | 11 |
| cli | settled | 18 | 17 | 8 | 8 | 45 | 0 | 13 |
| cli | run0 | 8 | 7 | 2 | 3 | 16 | 0 | 5 |
| cli | run1 | 8 | 6 | 3 | 4 | 16 | 0 | 3 |
| cli | run2 | 8 | 7 | 3 | 4 | 16 | 0 | 5 |
| luna-joint | en | 12 | 9 | 6 | 9 | 24 | 2 | 0 |
| luna-joint | ru | 12 | 12 | 12 | 12 | 24 | 2 | 0 |
| luna-joint | settled | 18 | 18 | 18 | 18 | 45 | 2 | 0 |
| luna-joint | run0 | 8 | 7 | 6 | 7 | 16 | 2 | 0 |
| luna-joint | run1 | 8 | 7 | 6 | 7 | 16 | 2 | 0 |
| luna-joint | run2 | 8 | 7 | 6 | 7 | 16 | 0 | 0 |
| luna-split | en | 12 | 9 | 4 | 8 | 24 | 7 | 1 |
| luna-split | ru | 12 | 10 | 6 | 8 | 24 | 3 | 1 |
| luna-split | settled | 18 | 15 | 10 | 12 | 45 | 10 | 2 |
| luna-split | run0 | 8 | 6 | 4 | 5 | 16 | 3 | 1 |
| luna-split | run1 | 8 | 7 | 3 | 6 | 16 | 3 | 1 |
| luna-split | run2 | 8 | 6 | 3 | 5 | 16 | 4 | 0 |
| astra-joint | en | 12 | 12 | 6 | 12 | 24 | 2 | 0 |
| astra-joint | ru | 12 | 12 | 12 | 12 | 24 | 3 | 0 |
| astra-joint | settled | 18 | 18 | 18 | 18 | 45 | 5 | 0 |
| astra-joint | run0 | 8 | 8 | 6 | 8 | 16 | 2 | 0 |
| astra-joint | run1 | 8 | 8 | 6 | 8 | 16 | 1 | 0 |
| astra-joint | run2 | 8 | 8 | 6 | 8 | 16 | 2 | 0 |
| astra-split | en | 12 | 12 | 6 | 12 | 24 | 3 | 0 |
| astra-split | ru | 12 | 12 | 12 | 12 | 24 | 2 | 0 |
| astra-split | settled | 18 | 18 | 18 | 18 | 45 | 5 | 0 |
| astra-split | run0 | 8 | 8 | 6 | 8 | 16 | 2 | 0 |
| astra-split | run1 | 8 | 8 | 6 | 8 | 16 | 2 | 0 |
| astra-split | run2 | 8 | 8 | 6 | 8 | 16 | 1 | 0 |
