# Replay the experimental reader priors

Issue #268 implements arms B and C of the frozen #265 research protocol. Use the same recorded extractions and reader configuration in each run. The ordinary comparison omits the profile-priors option.

```sh
BRAINLINT_OFFLINE=1 brainlint check article.md --lang en --config readers.yaml \
  --backend replay --fixtures extraction.json --profile-priors priors.json --format json
```

Start with `{"version":1,"arm":"C","entries":[]}`. Each reader's `texts[].summary.reader_outcomes[].profile_priors.events` lists the terms and candidate propositions encountered in reading order. An absent prediction appears as `unavailable`. The term lookup uses the first grounded named surface for that concept. A proposition lookup uses the exact prerequisite text. No future sentences, annotations or diagnoses enter the key.

Each entry contains the exact `language`, `stereotype`, `goal`, ordered list of misconception texts in `misconceptions`, `kind` and `item`. These six fields identify the request across runs. Supply a `status` and a `quote` from the stereotype. Goal and misconceptions distinguish contexts; a quote from either alone cannot support a prediction. An unresolved prediction can use an empty quote.

| Kind | Status | Other fields |
| --- | --- | --- |
| term | known, recognized, unfamiliar, unresolved | Known supplies mastery 2, recognized 1, unfamiliar 0. Unresolved supplies no level. |
| proposition | supported, unfamiliar, unresolved | Supply scope as general, local or uncertain. Only a supported general proposition with a source quote can supply a profile warrant. |

In B, the term prior can affect term findings. Prerequisite decisions still use the ordinary reader's author and text evidence. In C, each unstated prerequisite requires its own evidence, even for familiar terms. An exact previously stated claim can support a premise. Inferred support for a general proposition applies only to that proposition. The observer supplies the scope and status; replay checks the key and supporting quote but cannot independently verify the observer's interpretation.

The trace records author overrides, accepted and unresolved predictions, and level changes from the text. Explicit term overlays, including zero, take precedence at first encounter. A later example can still teach the term. The ordinary decision priority still selects the visible warning for each reader. Additional candidates can appear in diagnostic metrics. Shared fixtures with frozen rule decisions cannot measure these arms; use their recorded extractions with deterministic decisions.
