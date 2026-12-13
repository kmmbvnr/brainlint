# Offline editorial scoring (#433)

From the repository root after installing the locked development dependencies, run

```sh
BRAINLINT_OFFLINE=1 uv run --offline --no-sync pytest -q tests/test_editorial_score.py
BRAINLINT_OFFLINE=1 uv run --offline --no-sync python -m tests.replay_editorial
```

The second command prints one JSON row per archived pass. It loads the original
scoring functions for the legacy columns. Neither command invokes a model.

## Reading the comparison

| Study and pass | Old proxy | Location hits / saved findings | Rule and line hits / typed findings | Independently judged |
| --- | ---: | ---: | ---: | ---: |
| #359 Brainlint 2 | 0.60 | 6/10 | 5/10 | 0/10 |
| #359 standalone Astra 1 | 0.40 | 8/20 | undefined | 0/20 |
| #425 shipped arm 1, pass 1 | 1.00 | 5/7 | 5/7 | 0/7 |
| #425 standalone Astra 1 | 0.5333 | 8/15 | undefined | 0/15 |

In #359 the CLI saved only the first finding per reading. Seven further findings
across three passes lack line, rule and advice. In #425 the historical CLI proxy
filters to RED001 and accepts adjacent lines. The new comparison includes every
saved diagnostic on the 24 panel readings and uses exact lines. Seven additional
harm regressions have no corresponding standalone arm and stay outside this panel.
The standalone outputs in both studies lack rule IDs. Neither study independently
reviewed every emitted edit in these records. The panel keys describe expected
locations and protected content. Actual helpful share and harm rates remain unknown.
The column differences therefore cannot establish a change in product quality.

## Input and denominators

Call `tests.editorial_score.score(key, rows, reviews)` separately per arm and pass.
Use a unique document/variant/reader ID for each key, including controls with an
empty list of marks. Expand CLI findings by affected reader before scoring, preserving
order. Supply each reader's diagnostics list under `diagnostics`, or one standalone
row with `line` and optional `rule`. Line numbers start at one. A standalone zero or
empty list means abstention. Flag upstream failures with `error` or `abstained_error`.
Omit missing cases. Missing and invalid cases contribute to all_marks but are excluded
from observed rates. Reject a run for comparison if either missing or invalid is nonzero. A lost failure flag in
an archive cannot be reconstructed from a blank answer.

Each metric reports its own numerator and denominator. Zero support yields a null
value. Line and rule counts use separate one-to-one matches per case. Rule precision
uses only typed findings. Rule recall is unavailable if any finding lacks a rule.
Supply independent reviews separately by case ID and zero-based finding index.
Link the zero-based mark index only when the advice addresses that specific need.
An independently useful extra finding can count toward helpful share without
increasing recall. A repeated fix for the same mark earns credit once.
For unlinked findings, reviewers must group equivalent advice for the same
reader and need in output order. Mark only the first useful instance as helpful.
Rate later repetitions with edit_helpful=false and retain any harm judgments.
The scorer cannot deduplicate unlinked findings automatically. Leave
disputed reviews out. Helpful share covers judged findings only. Useful recall
requires complete review coverage. For incomplete keys, location precision measures
agreement with the key and cannot estimate the false alarm rate.

## Migration map for research runners at cb8e9d7

Keep frozen files under docs/research unchanged. For the next run of each family,
adapt the saved rows and keys before scoring and retain all emitted advice.

| Directories | Adapter |
| --- | --- |
| luna-k3-validation, red001-argument-free | Use tests/replay_editorial.py for archives. Save full diagnostics and explicit failure flags in future runs. |
| luna-recall-recovery | In run_sealed.py migrate exact hits and false positives to the shared scorer. Empty output has undefined precision, including when both counts are zero. |
| lod003-context-gloss | Convert blockers and clean controls as below. Exclude the eight optional_info readings from both the scored key and output rows. Report their emitted and silent counts separately, outside helpful share and false alarms. |
| lod002-repeated-metaphor, lod003-precision-v8, lod003-stage2-role-gloss, lod003-stage3-predicates | Convert expected blockers to Mark lists and clean controls to empty lists. Preserve rule identity. |
| red001-stage3-split, red001-deletion-integrity, red001-dependency-predicate, red001-stage3-calibration, ref001-red001-bar, stage2-per-rule | Score each reader separately. Keep protected deletion checks alongside independent reviews. Report rule-filtered metrics separately from all advice. |
| reader-verified-shortening, reader-verified-shortening-v2 | Use ratio for safe precision with zero predicted safe cuts. Keep deletion confusion counts and whole-output review separate. |

The golden window and D9 span metrics in tests/quality_gate.py remain regression
checks. See #435 for D9 coverage and #436 for collecting independent reviews.
