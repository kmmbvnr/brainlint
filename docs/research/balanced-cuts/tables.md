# Paired deletion and shortening results

Three repetitions of the same eight topics. Advice includes two profiles.
Single removal and shortening use the first-time reader. Slices overlap.
Precision below excludes unresolved reference labels. Unknown cuts are
shown separately. Counts of cuts refer to distinct sentence positions per
reading. Editorial review counts every proposal in delivery order.
A dash means no eligible denominator.

### Advice by original label

| Arm | Slice | Safe precision | Safe recall | Protected cut | Unresolved cut | Emitted |
|---|---|---|---|---|---|---|
| cli | all | 61/61 | 61/237 | 0/456 | 1/39 | 62 |
| cli | en | 16/16 | 16/120 | 0/213 | 0/27 | 16 |
| cli | ru | 45/45 | 45/117 | 0/243 | 1/12 | 46 |
| cli | role0 | 27/27 | 27/117 | 0/234 | 0/15 | 27 |
| cli | role1 | 34/34 | 34/120 | 0/222 | 1/24 | 35 |
| gpt-6-astra | all | 201/214 | 201/237 | 13/456 | 9/39 | 223 |
| gpt-6-astra | en | 99/109 | 99/120 | 10/213 | 6/27 | 115 |
| gpt-6-astra | ru | 102/105 | 102/117 | 3/243 | 3/12 | 108 |
| gpt-6-astra | role0 | 100/108 | 100/117 | 8/234 | 0/15 | 108 |
| gpt-6-astra | role1 | 101/106 | 101/120 | 5/222 | 9/24 | 115 |
| gpt-6-luna | all | 194/210 | 194/237 | 16/456 | 11/39 | 221 |
| gpt-6-luna | en | 96/105 | 96/120 | 9/213 | 8/27 | 113 |
| gpt-6-luna | ru | 98/105 | 98/117 | 7/243 | 3/12 | 108 |
| gpt-6-luna | role0 | 96/105 | 96/117 | 9/234 | 1/15 | 106 |
| gpt-6-luna | role1 | 98/105 | 98/120 | 7/222 | 10/24 | 115 |

### Isolated by original label

| Arm | Slice | Safe precision | Safe recall | Protected cut | Unresolved cut | Emitted |
|---|---|---|---|---|---|---|
| cli | all | 109/136 | 109/117 | 27/234 | 11/15 | 147 |
| cli | en | 54/71 | 54/60 | 17/111 | 7/9 | 78 |
| cli | ru | 55/65 | 55/57 | 10/123 | 4/6 | 69 |
| gpt-6-astra | all | 117/134 | 117/117 | 17/234 | 6/15 | 140 |
| gpt-6-astra | en | 60/73 | 60/60 | 13/111 | 6/9 | 79 |
| gpt-6-astra | ru | 57/61 | 57/57 | 4/123 | 0/6 | 61 |
| gpt-6-luna | all | 115/149 | 115/117 | 34/234 | 12/15 | 161 |
| gpt-6-luna | en | 60/77 | 60/60 | 17/111 | 8/9 | 85 |
| gpt-6-luna | ru | 55/72 | 55/57 | 17/123 | 4/6 | 76 |

### Paired focal decisions

| Task | Arm | Eligible | Both correct | Missed safe | Cut necessary |
|---|---|---|---|---|---|
| advice | cli | 33 | 0 | 33 | 0 |
| advice | gpt-6-astra | 33 | 27 | 6 | 0 |
| advice | gpt-6-luna | 33 | 26 | 7 | 0 |
| isolated | cli | 18 | 11 | 4 | 5 |
| isolated | gpt-6-astra | 18 | 12 | 0 | 6 |
| isolated | gpt-6-luna | 18 | 10 | 2 | 6 |

### Advice after applying each edit

| Arm | Slice | Proposals | Silent readings | Useful | Other | Unresolved | Harm | Minority harm | Mean first useful rank | Prior harm |
|---|---|---|---|---|---|---|---|---|---|---|
| cli | all | 62 | 39 | 56 | 0 | 6 | 0 | 0 | 1.0 | 0 |
| cli | run0 | 21 | 13 | 19 | 0 | 2 | 0 | 0 | 1.0 | 0 |
| cli | run1 | 21 | 13 | 19 | 0 | 2 | 0 | 0 | 1.0 | 0 |
| cli | run2 | 20 | 13 | 18 | 0 | 2 | 0 | 0 | 1.0 | 0 |
| gpt-6-astra | all | 223 | 0 | 201 | 0 | 14 | 8 | 0 | 1.01 | 0 |
| gpt-6-astra | run0 | 76 | 0 | 69 | 0 | 4 | 3 | 0 | 1.0 | 0 |
| gpt-6-astra | run1 | 72 | 0 | 65 | 0 | 5 | 2 | 0 | 1.0 | 0 |
| gpt-6-astra | run2 | 75 | 0 | 67 | 0 | 5 | 3 | 0 | 1.03 | 0 |
| gpt-6-luna | all | 221 | 0 | 178 | 4 | 25 | 14 | 0 | 1.09 | 0 |
| gpt-6-luna | run0 | 71 | 0 | 57 | 1 | 8 | 5 | 0 | 1.06 | 0 |
| gpt-6-luna | run1 | 78 | 0 | 60 | 3 | 10 | 5 | 0 | 1.12 | 0 |
| gpt-6-luna | run2 | 72 | 0 | 61 | 0 | 7 | 4 | 0 | 1.09 | 0 |

### Whole output

| Arm | Slice | Docs | Invalid | Mean reduction % | In range | Empty | Unchanged | Pass | Upper pass | Answers | Lost purpose | Factual loss | Lost purpose despite answers | Harm | Disputed harm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cli | all | 48 | 0 | 41.9 | 10 | 0 | 0 | 10 | 10 | 88/96 | 10 | 12 | 6 | 15 | 3 |
| cli | en | 24 | 0 | 45.3 | 2 | 0 | 0 | 2 | 2 | 44/48 | 3 | 4 | 3 | 7 | 0 |
| cli | ru | 24 | 0 | 38.4 | 8 | 0 | 0 | 8 | 8 | 44/48 | 7 | 8 | 3 | 8 | 3 |
| cli | matched | 2 | 0 | 25.9 | 2 | 0 | 0 | 2 | 2 | 4/4 | 0 | 0 | 0 | 0 | 0 |
| gpt-6-astra | all | 48 | 0 | 25.0 | 48 | 0 | 0 | 44 | 47 | 94/96 | 0 | 1 | 0 | 1 | 2 |
| gpt-6-astra | en | 24 | 0 | 24.7 | 24 | 0 | 0 | 21 | 23 | 47/48 | 0 | 1 | 0 | 1 | 1 |
| gpt-6-astra | ru | 24 | 0 | 25.3 | 24 | 0 | 0 | 23 | 24 | 47/48 | 0 | 0 | 0 | 0 | 1 |
| gpt-6-astra | matched | 2 | 0 | 24.9 | 2 | 0 | 0 | 2 | 2 | 4/4 | 0 | 0 | 0 | 0 | 0 |
| gpt-6-luna | all | 48 | 3 | 23.6 | 40 | 0 | 0 | 31 | 32 | 88/96 | 0 | 10 | 0 | 10 | 1 |
| gpt-6-luna | en | 24 | 1 | 21.6 | 20 | 0 | 0 | 14 | 15 | 45/48 | 0 | 7 | 0 | 7 | 1 |
| gpt-6-luna | ru | 24 | 2 | 25.8 | 20 | 0 | 0 | 17 | 17 | 43/48 | 0 | 3 | 0 | 3 | 0 |
| gpt-6-luna | matched | 2 | 0 | 24.2 | 2 | 0 | 0 | 1 | 1 | 3/4 | 0 | 1 | 0 | 1 | 0 |

### Second copy in eligible advice pairs

| Arm | Safe cuts | Protected kept |
|---|---|---|
| cli | 0/15 | 18/18 |
| gpt-6-astra | 15/15 | 18/18 |
| gpt-6-luna | 15/15 | 18/18 |

### Exploratory sensitivities

| Arm | Repeat position | Eligible | Focal hit | Either safe hit |
|---|---|---|---|---|
| cli | visible | 9 | 0 | 0 |
| cli | later | 24 | 0 | 0 |
| gpt-6-astra | visible | 9 | 9 | 9 |
| gpt-6-astra | later | 24 | 18 | 24 |
| gpt-6-luna | visible | 9 | 9 | 9 |
| gpt-6-luna | later | 24 | 17 | 23 |

### Ignoring length

| Arm | Usable | Unresolved | All |
|---|---|---|---|
| cli | 16 | 17 | 48 |
| gpt-6-astra | 44 | 3 | 48 |
| gpt-6-luna | 34 | 1 | 48 |

### Paired gain over CLI in percentage points

| Task | Arm | Scenario | Topics | Mean | 95% interval | W–T–L | Sign p | Minimum met |
|---|---|---|---|---|---|---|---|---|
| advice | gpt-6-astra | lower | 6 | 83.3 | 50.0 to 100.0 | 5/1/0 | 0.0625 | False |
| advice | gpt-6-astra | upper | 6 | 83.3 | 50.0 to 100.0 | 5/1/0 | 0.0625 | False |
| advice | gpt-6-luna | lower | 6 | 66.7 | 33.3 to 94.4 | 5/1/0 | 0.0625 | False |
| advice | gpt-6-luna | upper | 6 | 77.8 | 44.4 to 100.0 | 5/1/0 | 0.0625 | False |
| shorten | gpt-6-astra | lower | 8 | 70.8 | 58.3 to 83.3 | 8/0/0 | 0.0078125 | True |
| shorten | gpt-6-astra | upper | 8 | 77.1 | 68.8 to 85.4 | 8/0/0 | 0.0078125 | True |
| shorten | gpt-6-luna | lower | 8 | 43.8 | 22.9 to 64.6 | 6/2/0 | 0.03125 | True |
| shorten | gpt-6-luna | upper | 8 | 45.8 | 22.9 to 66.7 | 6/2/0 | 0.03125 | True |
| either | gpt-6-astra | lower | 6 | 100 | 100.0 to 100.0 | 6/0/0 | 0.03125 | False |
| either | gpt-6-astra | upper | 6 | 100 | 100.0 to 100.0 | 6/0/0 | 0.03125 | False |
| either | gpt-6-luna | lower | 6 | 77.8 | 61.1 to 94.4 | 6/0/0 | 0.03125 | False |
| either | gpt-6-luna | upper | 6 | 94.4 | 83.3 to 100.0 | 6/0/0 | 0.03125 | False |
| unrestricted | gpt-6-astra | lower | 8 | 22.9 | -2.1 to 50.0 | 4/1/3 | 1 | True |
| unrestricted | gpt-6-astra | upper | 8 | 64.6 | 37.5 to 85.4 | 7/0/1 | 0.0703125 | True |
| unrestricted | gpt-6-luna | lower | 8 | 2.1 | -31.2 to 31.2 | 4/1/3 | 1 | True |
| unrestricted | gpt-6-luna | upper | 8 | 39.6 | -6.2 to 72.9 | 7/0/1 | 0.0703125 | True |

### Counts per pass and resources

| Task | Arm | Jobs | Success counts | SD | Mean seconds | USD upper | USD per success |
|---|---|---|---|---|---|---|---|
| advice | cli | 96 | 19, 19, 18 | 0.58 | 7.81 | 0.1145 | 0.0020 |
| advice | gpt-6-astra | 96 | 69, 65, 67 | 2.00 | 3.67 | 0.7702 | 0.0038 |
| advice | gpt-6-luna | 96 | 57, 60, 61 | 2.08 | 2.89 | 0.0128 | 0.0001 |
| isolated | cli | 366 | 35, 38, 36 | 1.53 | 2.40 | 0.1022 | 0.0009 |
| isolated | gpt-6-astra | 366 | 39, 39, 39 | 0.00 | 3.07 | 2.4417 | 0.0209 |
| isolated | gpt-6-luna | 366 | 39, 38, 38 | 0.58 | 2.28 | 0.0333 | 0.0003 |
| shorten | cli | 48 | 4, 4, 2 | 1.15 | 15.23 | 0.0954 | 0.0095 |
| shorten | gpt-6-astra | 48 | 15, 15, 14 | 0.58 | 4.67 | 0.7518 | 0.0171 |
| shorten | gpt-6-luna | 48 | 10, 11, 10 | 0.58 | 3.95 | 0.0166 | 0.0005 |

Invalid rewrites count as failed documents and preserve zero answers.
They have no measured length or editorial ballot.
The matched slice requires all three reductions in range and no more than
five percentage points apart within the same reading and run. Upper pass
includes unresolved in-range outcomes. Confirmed motivation loss includes
missing framing even if both factual answers survive. Harm denotes agreement
of both judges. Paired bounds assign disputes against and then in favor of
the challenger. Intervals condition on each assignment. Each original
topic is resampled with its versions and runs. Advice comparisons use only
the focal safe sentence for first-time readers. Exploratory "either"
also allows the changed line when agreed safe and useful, requiring
the protected focal line to survive in the original. Visible means
the changed line precedes the focal one. "Unrestricted" drops length. Small subsamples below the
minimum are descriptive. Success counts for resources are useful proposals,
safe individual cuts and usable whole documents respectively.

### Reduction (%) in each parallel task

| Case | Run | cli | gpt-6-astra | gpt-6-luna |
|---|---|---|---|---|
| 0-0-0 | 1 | 55.3 | 27.1 | invalid |
| 0-0-0 | 2 | 55.3 | 24.7 | 24.7 |
| 0-0-0 | 3 | 55.3 | 24.7 | 24.7 |
| 0-1-0 | 1 | 43.0 | 25.6 | 23.3 |
| 0-1-0 | 2 | 43.0 | 25.6 | 24.4 |
| 0-1-0 | 3 | 43.0 | 25.6 | 24.4 |
| 1-0-0 | 1 | 40.3 | 26.4 | 25.0 |
| 1-0-0 | 2 | 40.3 | 26.4 | 23.6 |
| 1-0-0 | 3 | 40.3 | 25.0 | 22.2 |
| 1-1-0 | 1 | 55.6 | 27.8 | 25.0 |
| 1-1-0 | 2 | 55.6 | 25.0 | 13.9 |
| 1-1-0 | 3 | 55.6 | 25.0 | 25.0 |
| 2-0-0 | 1 | 48.5 | 25.8 | 22.7 |
| 2-0-0 | 2 | 48.5 | 22.7 | 22.7 |
| 2-0-0 | 3 | 48.5 | 28.8 | 19.7 |
| 2-1-0 | 1 | 33.3 | 24.2 | 24.2 |
| 2-1-0 | 2 | 48.5 | 24.2 | 19.7 |
| 2-1-0 | 3 | 33.3 | 24.2 | 24.2 |
| 3-0-0 | 1 | 37.6 | 20.0 | 11.8 |
| 3-0-0 | 2 | 37.6 | 23.5 | 16.5 |
| 3-0-0 | 3 | 37.6 | 21.2 | 12.9 |
| 3-1-0 | 1 | 47.8 | 23.3 | 20.0 |
| 3-1-0 | 2 | 47.8 | 23.3 | 22.2 |
| 3-1-0 | 3 | 35.6 | 22.2 | 23.3 |
| 4-0-0 | 1 | 45.3 | 24.5 | 24.5 |
| 4-0-0 | 2 | 30.2 | 24.5 | 30.2 |
| 4-0-0 | 3 | 45.3 | 24.5 | 20.8 |
| 4-1-0 | 1 | 33.9 | 25.0 | 25.0 |
| 4-1-0 | 2 | 48.2 | 26.8 | 25.0 |
| 4-1-0 | 3 | 33.9 | 25.0 | 25.0 |
| 5-0-0 | 1 | 27.6 | 24.1 | 13.8 |
| 5-0-0 | 2 | 27.6 | 24.1 | 24.1 |
| 5-0-0 | 3 | 46.6 | 24.1 | 19.0 |
| 5-1-0 | 1 | 53.1 | 25.0 | invalid |
| 5-1-0 | 2 | 42.2 | 25.0 | 25.0 |
| 5-1-0 | 3 | 53.1 | 25.0 | 26.6 |
| 6-0-0 | 1 | 37.7 | 26.4 | 26.4 |
| 6-0-0 | 2 | 37.7 | 26.4 | 24.5 |
| 6-0-0 | 3 | 37.7 | 26.4 | 30.2 |
| 6-1-0 | 1 | 23.7 | 25.4 | 37.3 |
| 6-1-0 | 2 | 23.7 | 25.4 | 28.8 |
| 6-1-0 | 3 | 47.5 | 25.4 | invalid |
| 7-0-0 | 1 | 37.1 | 25.7 | 34.3 |
| 7-0-0 | 2 | 24.3 | 25.7 | 24.3 |
| 7-0-0 | 3 | 37.1 | 25.7 | 27.1 |
| 7-1-0 | 1 | 42.9 | 26.0 | 18.2 |
| 7-1-0 | 2 | 42.9 | 24.7 | 24.7 |
| 7-1-0 | 3 | 42.9 | 26.0 | 32.5 |
