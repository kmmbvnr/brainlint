# Input comparisons

Each rule has 24 positive readings and 72 controls per arm, three runs
per case. Pre is an exact incremental candidate. Hit is exact after
verification. Good requires both reviewers to accept the edit. Upper
includes disputed exact hits. Stable includes unanimous silence. Harm
and pending cover every delivered proposal, even on a different label.
Cost and elapsed worker seconds per success include all controls.
First reports mean delivered rank among successes. Earlier counts
confirmed harms preceding a first success. Silence is on positives.

## LOD002

### Author utility

| Arm | Pre | Hit | Good | Upper | Silence | All edits | Label edits | Label precision | All precision | Harm | Label harm | Pending | Minority harm | First | Earlier | Stable of 32 | Failed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | 20 | 20 | 8 | 8 | 1 | 37 | 22 | 0.3636 | 0.2162 | 13 | 12 | 9 | 1 | 1.0 | 0 | 27 | 0 |
| reset | 19 | 19 | 7 | 7 | 2 | 30 | 20 | 0.35 | 0.2333 | 14 | 12 | 5 | 1 | 1.0 | 0 | 28 | 0 |
| current | 15 | 15 | 7 | 8 | 1 | 68 | 34 | 0.2059 | 0.1029 | 9 | 8 | 14 | 3 | 1.0 | 0 | 25 | 0 |
| neutral | 12 | 12 | 1 | 1 | 10 | 32 | 24 | 0.0417 | 0.0312 | 12 | 11 | 4 | 0 | 1.0 | 0 | 30 | 0 |
| shuffle | 21 | 21 | 8 | 9 | 0 | 52 | 38 | 0.2105 | 0.1538 | 13 | 12 | 11 | 1 | 1.0 | 0 | 26 | 0 |
| gpt-6-luna | — | 22 | 18 | 20 | 1 | 67 | 54 | 0.3333 | 0.2687 | 13 | 13 | 23 | 1 | 1.0556 | 0 | 22 | 0 |
| gpt-6-astra | — | 24 | 22 | 22 | 0 | 68 | 50 | 0.44 | 0.3235 | 2 | 2 | 27 | 0 | 1.0909 | 0 | 29 | 0 |

### Controls with any matching label and resources

| Arm | Supplied | Informed | Both | Settled | Disputed | USD | Mean s | USD per good | Sec per good |
|---|---|---|---|---|---|---|---|---|---|
| cli | 2/24 | 0/24 | 0/24 | 2/63 | 0/9 | 0.06044 | 4.1886 | 0.0076 | 50.2632 |
| reset | 1/24 | 0/24 | 0/24 | 1/63 | 0/9 | 0.0589 | 4.101 | 0.0084 | 56.2425 |
| current | 18/24 | 0/24 | 1/24 | 18/63 | 1/9 | 0.06927 | 5.4056 | 0.0099 | 74.1338 |
| neutral | 0/24 | 12/24 | 0/24 | 9/63 | 3/9 | 0.05356 | 3.5207 | 0.0536 | 337.9864 |
| shuffle | 0/24 | 17/24 | 0/24 | 16/63 | 1/9 | 0.06804 | 4.8296 | 0.0085 | 57.9555 |
| gpt-6-luna | 12/24 | 14/24 | 6/24 | 24/63 | 8/9 | 0.01422 | 2.3973 | 0.0008 | 12.7854 |
| gpt-6-astra | 9/24 | 11/24 | 5/24 | 16/63 | 9/9 | 0.98471 | 4.3517 | 0.0448 | 18.9893 |

### Overlapping slices

| Arm | Slice | Hit | Good | Positive | Control alert | Controls | All edits | Harm |
|---|---|---|---|---|---|---|---|---|
| cli | en | 11 | 4 | 12 | 1 | 36 | 20 | 8 |
| cli | ru | 9 | 4 | 12 | 1 | 36 | 17 | 5 |
| cli | MDN | 12 | 7 | 12 | 1 | 36 | 20 | 5 |
| cli | Kubernetes | 8 | 1 | 12 | 1 | 36 | 17 | 8 |
| cli | run0 | 6 | 2 | 8 | 0 | 24 | 11 | 4 |
| cli | run1 | 7 | 3 | 8 | 1 | 24 | 12 | 5 |
| cli | run2 | 7 | 3 | 8 | 1 | 24 | 14 | 4 |
| reset | en | 9 | 2 | 12 | 0 | 36 | 17 | 9 |
| reset | ru | 10 | 5 | 12 | 1 | 36 | 13 | 5 |
| reset | MDN | 12 | 5 | 12 | 1 | 36 | 16 | 7 |
| reset | Kubernetes | 7 | 2 | 12 | 0 | 36 | 14 | 7 |
| reset | run0 | 5 | 3 | 8 | 0 | 24 | 9 | 2 |
| reset | run1 | 8 | 2 | 8 | 0 | 24 | 10 | 7 |
| reset | run2 | 6 | 2 | 8 | 1 | 24 | 11 | 5 |
| current | en | 6 | 3 | 12 | 9 | 36 | 38 | 4 |
| current | ru | 9 | 4 | 12 | 10 | 36 | 30 | 5 |
| current | MDN | 8 | 5 | 12 | 8 | 36 | 30 | 4 |
| current | Kubernetes | 7 | 2 | 12 | 11 | 36 | 38 | 5 |
| current | run0 | 5 | 2 | 8 | 7 | 24 | 21 | 4 |
| current | run1 | 6 | 4 | 8 | 7 | 24 | 25 | 3 |
| current | run2 | 4 | 1 | 8 | 5 | 24 | 22 | 2 |
| neutral | en | 4 | 0 | 12 | 3 | 36 | 14 | 7 |
| neutral | ru | 8 | 1 | 12 | 9 | 36 | 18 | 5 |
| neutral | MDN | 6 | 0 | 12 | 6 | 36 | 13 | 5 |
| neutral | Kubernetes | 6 | 1 | 12 | 6 | 36 | 19 | 7 |
| neutral | run0 | 5 | 0 | 8 | 4 | 24 | 11 | 5 |
| neutral | run1 | 3 | 1 | 8 | 4 | 24 | 10 | 3 |
| neutral | run2 | 4 | 0 | 8 | 4 | 24 | 11 | 4 |
| shuffle | en | 10 | 4 | 12 | 7 | 36 | 29 | 8 |
| shuffle | ru | 11 | 4 | 12 | 10 | 36 | 23 | 5 |
| shuffle | MDN | 12 | 6 | 12 | 11 | 36 | 23 | 6 |
| shuffle | Kubernetes | 9 | 2 | 12 | 6 | 36 | 29 | 7 |
| shuffle | run0 | 8 | 4 | 8 | 5 | 24 | 18 | 4 |
| shuffle | run1 | 7 | 1 | 8 | 6 | 24 | 18 | 7 |
| shuffle | run2 | 6 | 3 | 8 | 6 | 24 | 16 | 2 |
| gpt-6-luna | en | 11 | 9 | 12 | 16 | 36 | 33 | 13 |
| gpt-6-luna | ru | 11 | 9 | 12 | 16 | 36 | 34 | 0 |
| gpt-6-luna | MDN | 10 | 9 | 12 | 20 | 36 | 39 | 9 |
| gpt-6-luna | Kubernetes | 12 | 9 | 12 | 12 | 36 | 28 | 4 |
| gpt-6-luna | run0 | 7 | 4 | 8 | 11 | 24 | 23 | 5 |
| gpt-6-luna | run1 | 7 | 6 | 8 | 9 | 24 | 21 | 4 |
| gpt-6-luna | run2 | 8 | 8 | 8 | 12 | 24 | 23 | 4 |
| gpt-6-astra | en | 12 | 12 | 12 | 6 | 36 | 24 | 0 |
| gpt-6-astra | ru | 12 | 10 | 12 | 19 | 36 | 44 | 2 |
| gpt-6-astra | MDN | 12 | 12 | 12 | 16 | 36 | 41 | 0 |
| gpt-6-astra | Kubernetes | 12 | 10 | 12 | 9 | 36 | 27 | 2 |
| gpt-6-astra | run0 | 8 | 7 | 8 | 9 | 24 | 23 | 1 |
| gpt-6-astra | run1 | 8 | 7 | 8 | 8 | 24 | 22 | 1 |
| gpt-6-astra | run2 | 8 | 8 | 8 | 8 | 24 | 23 | 0 |

### Paired percentage points, A minus B

| A | B | Case | Endpoint | Mean | Low | High | Positive–tie–negative | Sign p |
|---|---|---|---|---|---|---|---|---|
| cli | neutral | clear | incremental | 12.5 | 0.0 | 29.2 | 2/6/0 | 0.5 |
| cli | neutral | clear | target | 8.3 | 0.0 | 20.8 | 2/6/0 | 0.5 |
| cli | neutral | known-missing | incremental | -50.0 | -75.0 | -25.0 | 0/4/4 | 0.125 |
| cli | neutral | known-missing | target | -50.0 | -75.0 | -25.0 | 0/4/4 | 0.125 |
| cli | neutral | positive | incremental | 33.3 | 4.2 | 66.7 | 4/2/2 | 0.6875 |
| cli | neutral | positive | possible | 29.2 | 4.2 | 62.5 | 3/5/0 | 0.25 |
| cli | neutral | positive | target | 33.3 | 4.2 | 66.7 | 4/2/2 | 0.6875 |
| cli | neutral | positive | useful | 29.2 | 4.2 | 62.5 | 3/5/0 | 0.25 |
| cli | reset | clear | incremental | 0.0 | -8.3 | 8.3 | 1/6/1 | 1 |
| cli | reset | clear | target | 4.2 | 0.0 | 12.5 | 1/7/0 | 1 |
| cli | reset | known-missing | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | known-missing | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | positive | incremental | 4.2 | -8.3 | 12.5 | 2/5/1 | 1 |
| cli | reset | positive | possible | 4.2 | -8.3 | 20.8 | 1/6/1 | 1 |
| cli | reset | positive | target | 4.2 | -8.3 | 12.5 | 2/5/1 | 1 |
| cli | reset | positive | useful | 4.2 | -8.3 | 20.8 | 1/6/1 | 1 |
| cli | shuffle | clear | incremental | 12.5 | 0.0 | 29.2 | 2/6/0 | 0.5 |
| cli | shuffle | clear | target | 8.3 | 0.0 | 20.8 | 2/6/0 | 0.5 |
| cli | shuffle | known-missing | incremental | -75.0 | -91.7 | -54.2 | 0/1/7 | 0.0156 |
| cli | shuffle | known-missing | target | -70.8 | -91.7 | -45.8 | 0/1/7 | 0.0156 |
| cli | shuffle | positive | incremental | -4.2 | -20.8 | 8.3 | 1/6/1 | 1 |
| cli | shuffle | positive | possible | 0.0 | -29.2 | 33.3 | 2/3/3 | 1 |
| cli | shuffle | positive | target | -4.2 | -20.8 | 8.3 | 1/6/1 | 1 |
| cli | shuffle | positive | useful | -4.2 | -37.5 | 33.3 | 2/3/3 | 1 |
| gpt-6-astra | cli | clear | target | 25.0 | 0.0 | 54.2 | 3/4/1 | 0.625 |
| gpt-6-astra | cli | known-missing | target | 45.8 | 16.7 | 75.0 | 4/4/0 | 0.125 |
| gpt-6-astra | cli | positive | possible | 58.3 | 29.2 | 83.3 | 6/2/0 | 0.0312 |
| gpt-6-astra | cli | positive | target | 16.7 | 4.2 | 33.3 | 3/5/0 | 0.25 |
| gpt-6-astra | cli | positive | useful | 58.3 | 29.2 | 83.3 | 6/2/0 | 0.0312 |
| gpt-6-luna | cli | clear | target | 20.8 | -4.2 | 45.8 | 3/4/1 | 0.625 |
| gpt-6-luna | cli | known-missing | target | 54.2 | 29.2 | 83.3 | 6/2/0 | 0.0312 |
| gpt-6-luna | cli | positive | possible | 50.0 | 12.5 | 83.3 | 6/0/2 | 0.2891 |
| gpt-6-luna | cli | positive | target | 8.3 | -12.5 | 29.2 | 3/3/2 | 1 |
| gpt-6-luna | cli | positive | useful | 41.7 | 4.2 | 75.0 | 6/0/2 | 0.2891 |
| reset | current | clear | incremental | -66.7 | -91.7 | -37.5 | 0/2/6 | 0.0312 |
| reset | current | clear | target | -70.8 | -91.7 | -45.8 | 0/1/7 | 0.0156 |
| reset | current | known-missing | incremental | -4.2 | -12.5 | 0.0 | 0/7/1 | 1 |
| reset | current | known-missing | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| reset | current | positive | incremental | 16.7 | -16.7 | 45.8 | 4/3/1 | 0.375 |
| reset | current | positive | possible | 0.0 | -20.8 | 20.8 | 3/2/3 | 1 |
| reset | current | positive | target | 16.7 | -16.7 | 45.8 | 4/3/1 | 0.375 |
| reset | current | positive | useful | -4.2 | -20.8 | 12.5 | 2/3/3 | 1 |

### Positive useful hits out of three

| Topic | Language | Keep | cli | reset | current | neutral | shuffle | gpt-6-luna | gpt-6-astra |
|---|---|---|---|---|---|---|---|---|---|
| 0 | en | True | 3 | 1 | 2 | 0 | 0 | 2 | 3 |
| 1 | en | True | 1 | 1 | 0 | 0 | 2 | 3 | 3 |
| 2 | ru | True | 0 | 0 | 1 | 0 | 1 | 2 | 3 |
| 3 | ru | True | 3 | 3 | 2 | 0 | 3 | 2 | 3 |
| 4 | en | True | 0 | 0 | 0 | 0 | 0 | 1 | 3 |
| 5 | en | True | 0 | 0 | 1 | 0 | 2 | 3 | 3 |
| 6 | ru | False | 0 | 0 | 0 | 0 | 0 | 3 | 1 |
| 7 | ru | True | 1 | 2 | 1 | 1 | 0 | 2 | 3 |

CLI minus reset, settled successes on 7 retained topics 4.8 points (-9.5 to 23.8). Below minimum.

## LOD003

### Author utility

| Arm | Pre | Hit | Good | Upper | Silence | All edits | Label edits | Label precision | All precision | Harm | Label harm | Pending | Minority harm | First | Earlier | Stable of 32 | Failed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | 20 | 20 | 15 | 18 | 3 | 32 | 31 | 0.4839 | 0.4688 | 2 | 1 | 6 | 3 | 1.2 | 0 | 31 | 0 |
| reset | 20 | 20 | 15 | 17 | 3 | 30 | 28 | 0.5357 | 0.5 | 2 | 1 | 5 | 2 | 1.1333 | 0 | 31 | 0 |
| current | 21 | 21 | 16 | 19 | 3 | 56 | 53 | 0.3019 | 0.2857 | 3 | 3 | 13 | 6 | 1.0625 | 0 | 30 | 0 |
| neutral | 4 | 4 | 3 | 4 | 20 | 10 | 8 | 0.375 | 0.3 | 3 | 1 | 1 | 1 | 1.0 | 0 | 31 | 0 |
| shuffle | 19 | 19 | 14 | 18 | 5 | 58 | 53 | 0.2642 | 0.2414 | 5 | 2 | 16 | 7 | 1.2143 | 1 | 31 | 0 |
| gpt-6-luna | — | 19 | 11 | 15 | 0 | 108 | 23 | 0.4783 | 0.1019 | 21 | 2 | 52 | 9 | 1.0 | 0 | 28 | 0 |
| gpt-6-astra | — | 24 | 18 | 23 | 0 | 119 | 29 | 0.6207 | 0.1513 | 1 | 0 | 58 | 4 | 1.0556 | 0 | 32 | 0 |

### Controls with any matching label and resources

| Arm | Supplied | Informed | Both | Settled | Disputed | USD | Mean s | USD per good | Sec per good |
|---|---|---|---|---|---|---|---|---|---|
| cli | 5/24 | 1/24 | 1/24 | 6/54 | 1/18 | 0.06056 | 4.1792 | 0.004 | 26.7468 |
| reset | 4/24 | 0/24 | 1/24 | 4/54 | 1/18 | 0.05788 | 3.7857 | 0.0039 | 24.2283 |
| current | 21/24 | 1/24 | 1/24 | 18/54 | 5/18 | 0.06466 | 4.6533 | 0.004 | 27.92 |
| neutral | 0/24 | 3/24 | 1/24 | 3/54 | 1/18 | 0.0459 | 2.8507 | 0.0153 | 91.2215 |
| shuffle | 6/24 | 18/24 | 3/24 | 24/54 | 3/18 | 0.07273 | 5.2925 | 0.0052 | 36.2915 |
| gpt-6-luna | 4/24 | 0/24 | 0/24 | 4/54 | 0/18 | 0.01603 | 2.5875 | 0.0015 | 22.5817 |
| gpt-6-astra | 4/24 | 0/24 | 0/24 | 4/54 | 0/18 | 1.19167 | 5.0549 | 0.0662 | 26.9597 |

### Overlapping slices

| Arm | Slice | Hit | Good | Positive | Control alert | Controls | All edits | Harm |
|---|---|---|---|---|---|---|---|---|
| cli | en | 8 | 6 | 12 | 5 | 36 | 18 | 2 |
| cli | ru | 12 | 9 | 12 | 2 | 36 | 14 | 0 |
| cli | MDN | 9 | 6 | 12 | 0 | 36 | 9 | 0 |
| cli | Kubernetes | 11 | 9 | 12 | 7 | 36 | 23 | 2 |
| cli | run0 | 7 | 5 | 8 | 3 | 24 | 12 | 1 |
| cli | run1 | 6 | 5 | 8 | 3 | 24 | 11 | 1 |
| cli | run2 | 7 | 5 | 8 | 1 | 24 | 9 | 0 |
| reset | en | 8 | 5 | 12 | 4 | 36 | 16 | 2 |
| reset | ru | 12 | 10 | 12 | 1 | 36 | 14 | 0 |
| reset | MDN | 9 | 7 | 12 | 0 | 36 | 9 | 0 |
| reset | Kubernetes | 11 | 8 | 12 | 5 | 36 | 21 | 2 |
| reset | run0 | 7 | 4 | 8 | 1 | 24 | 9 | 0 |
| reset | run1 | 6 | 6 | 8 | 2 | 24 | 11 | 1 |
| reset | run2 | 7 | 5 | 8 | 2 | 24 | 10 | 1 |
| current | en | 9 | 7 | 12 | 10 | 36 | 26 | 2 |
| current | ru | 12 | 9 | 12 | 13 | 36 | 30 | 1 |
| current | MDN | 12 | 7 | 12 | 11 | 36 | 24 | 2 |
| current | Kubernetes | 9 | 9 | 12 | 12 | 36 | 32 | 1 |
| current | run0 | 7 | 5 | 8 | 7 | 24 | 19 | 1 |
| current | run1 | 7 | 5 | 8 | 9 | 24 | 19 | 2 |
| current | run2 | 7 | 6 | 8 | 7 | 24 | 18 | 0 |
| neutral | en | 1 | 0 | 12 | 1 | 36 | 4 | 3 |
| neutral | ru | 3 | 3 | 12 | 3 | 36 | 6 | 0 |
| neutral | MDN | 3 | 3 | 12 | 3 | 36 | 6 | 0 |
| neutral | Kubernetes | 1 | 0 | 12 | 1 | 36 | 4 | 3 |
| neutral | run0 | 2 | 1 | 8 | 2 | 24 | 4 | 1 |
| neutral | run1 | 1 | 1 | 8 | 1 | 24 | 3 | 1 |
| neutral | run2 | 1 | 1 | 8 | 1 | 24 | 3 | 1 |
| shuffle | en | 7 | 5 | 12 | 12 | 36 | 28 | 4 |
| shuffle | ru | 12 | 9 | 12 | 15 | 36 | 30 | 1 |
| shuffle | MDN | 9 | 5 | 12 | 9 | 36 | 18 | 0 |
| shuffle | Kubernetes | 10 | 9 | 12 | 18 | 36 | 40 | 5 |
| shuffle | run0 | 6 | 4 | 8 | 9 | 24 | 19 | 0 |
| shuffle | run1 | 6 | 5 | 8 | 9 | 24 | 18 | 1 |
| shuffle | run2 | 7 | 5 | 8 | 9 | 24 | 21 | 4 |
| gpt-6-luna | en | 9 | 4 | 12 | 1 | 36 | 55 | 11 |
| gpt-6-luna | ru | 10 | 7 | 12 | 3 | 36 | 53 | 10 |
| gpt-6-luna | MDN | 10 | 5 | 12 | 0 | 36 | 52 | 11 |
| gpt-6-luna | Kubernetes | 9 | 6 | 12 | 4 | 36 | 56 | 10 |
| gpt-6-luna | run0 | 6 | 3 | 8 | 1 | 24 | 35 | 6 |
| gpt-6-luna | run1 | 7 | 3 | 8 | 1 | 24 | 37 | 7 |
| gpt-6-luna | run2 | 6 | 5 | 8 | 2 | 24 | 36 | 8 |
| gpt-6-astra | en | 12 | 9 | 12 | 0 | 36 | 59 | 0 |
| gpt-6-astra | ru | 12 | 9 | 12 | 4 | 36 | 60 | 1 |
| gpt-6-astra | MDN | 12 | 11 | 12 | 1 | 36 | 58 | 0 |
| gpt-6-astra | Kubernetes | 12 | 7 | 12 | 3 | 36 | 61 | 1 |
| gpt-6-astra | run0 | 8 | 6 | 8 | 1 | 24 | 39 | 0 |
| gpt-6-astra | run1 | 8 | 6 | 8 | 1 | 24 | 39 | 0 |
| gpt-6-astra | run2 | 8 | 6 | 8 | 2 | 24 | 41 | 1 |

### Paired percentage points, A minus B

| A | B | Case | Endpoint | Mean | Low | High | Positive–tie–negative | Sign p |
|---|---|---|---|---|---|---|---|---|
| cli | neutral | clear | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | neutral | clear | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | neutral | known-missing | incremental | -12.5 | -37.5 | 0.0 | 0/7/1 | 1 |
| cli | neutral | known-missing | target | -12.5 | -37.5 | 0.0 | 0/7/1 | 1 |
| cli | neutral | positive | incremental | 66.7 | 33.3 | 91.7 | 6/2/0 | 0.0312 |
| cli | neutral | positive | possible | 62.5 | 25.0 | 87.5 | 5/3/0 | 0.0625 |
| cli | neutral | positive | target | 66.7 | 33.3 | 91.7 | 6/2/0 | 0.0312 |
| cli | neutral | positive | useful | 45.8 | 8.3 | 87.5 | 4/3/1 | 0.375 |
| cli | reset | clear | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | clear | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | known-missing | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | known-missing | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | positive | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | positive | possible | 12.5 | 0.0 | 29.2 | 2/6/0 | 0.5 |
| cli | reset | positive | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | reset | positive | useful | -8.3 | -33.3 | 8.3 | 1/6/1 | 1 |
| cli | shuffle | clear | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | shuffle | clear | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| cli | shuffle | known-missing | incremental | -75.0 | -100.0 | -50.0 | 0/2/6 | 0.0312 |
| cli | shuffle | known-missing | target | -75.0 | -100.0 | -50.0 | 0/2/6 | 0.0312 |
| cli | shuffle | positive | incremental | 4.2 | 0.0 | 12.5 | 1/7/0 | 1 |
| cli | shuffle | positive | possible | 16.7 | 0.0 | 41.7 | 2/6/0 | 0.5 |
| cli | shuffle | positive | target | 4.2 | 0.0 | 12.5 | 1/7/0 | 1 |
| cli | shuffle | positive | useful | -12.5 | -37.5 | 0.0 | 0/7/1 | 1 |
| gpt-6-astra | cli | clear | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| gpt-6-astra | cli | known-missing | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| gpt-6-astra | cli | positive | possible | 33.3 | 8.3 | 66.7 | 3/5/0 | 0.25 |
| gpt-6-astra | cli | positive | target | 16.7 | 0.0 | 37.5 | 2/6/0 | 0.5 |
| gpt-6-astra | cli | positive | useful | 0.0 | -20.8 | 25.0 | 1/5/2 | 1 |
| gpt-6-luna | cli | clear | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| gpt-6-luna | cli | known-missing | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| gpt-6-luna | cli | positive | possible | 0.0 | -29.2 | 29.2 | 3/2/3 | 1 |
| gpt-6-luna | cli | positive | target | -4.2 | -20.8 | 16.7 | 1/4/3 | 0.625 |
| gpt-6-luna | cli | positive | useful | -29.2 | -54.2 | -8.3 | 0/4/4 | 0.125 |
| reset | current | clear | incremental | -83.3 | -100.0 | -62.5 | 0/1/7 | 0.0156 |
| reset | current | clear | target | -83.3 | -100.0 | -62.5 | 0/1/7 | 0.0156 |
| reset | current | known-missing | incremental | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| reset | current | known-missing | target | 0 | 0.0 | 0.0 | 0/8/0 | 1 |
| reset | current | positive | incremental | -4.2 | -37.5 | 25.0 | 1/6/1 | 1 |
| reset | current | positive | possible | 4.2 | -12.5 | 29.2 | 1/5/2 | 1 |
| reset | current | positive | target | -4.2 | -37.5 | 25.0 | 1/6/1 | 1 |
| reset | current | positive | useful | -16.7 | -33.3 | -4.2 | 0/5/3 | 0.25 |

### Positive useful hits out of three

| Topic | Language | Keep | cli | reset | current | neutral | shuffle | gpt-6-luna | gpt-6-astra |
|---|---|---|---|---|---|---|---|---|---|
| 0 | en | True | 0 | 0 | 1 | 0 | 0 | 0 | 3 |
| 1 | en | True | 3 | 3 | 3 | 0 | 2 | 3 | 3 |
| 2 | ru | True | 0 | 1 | 0 | 0 | 0 | 0 | 2 |
| 3 | ru | True | 3 | 3 | 3 | 3 | 3 | 2 | 3 |
| 4 | en | True | 3 | 2 | 3 | 0 | 3 | 1 | 3 |
| 5 | en | False | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 6 | ru | True | 3 | 3 | 3 | 0 | 3 | 3 | 1 |
| 7 | ru | False | 3 | 3 | 3 | 0 | 3 | 2 | 3 |

CLI minus reset, settled successes on 6 retained topics 0.0 points (-11.1 to 11.1). Below minimum.

Utility precision credits only one exact useful finding per positive.
Control counts overlap across columns. In paired comparisons useful
assigns disputes against A and possible assigns them in favor of A.
Target and incremental count only line three. Positive signs on controls
mean more alerts. Intervals are stratified 95% topic bootstraps. The
full metrics also contain the known-early comparisons.
