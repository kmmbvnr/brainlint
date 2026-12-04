# When can one edit help every reader?

The event-loop example and a synthetic missing-premise control both produced the same all-reader rewrite advice on `27a4415`. One common edit fits only the control. Counting affected readers identifies the breadth of a problem. Choosing an edit requires comparing the reasons attached to those readers. [Calibration issue](https://github.com/kmmbvnr/brainlint/issues/55) · [Current advice selection](../../src/brainlint/divergence.py)

| Case | Final reader evidence | Writer's judgment |
|---|---|---|
| EN event-loop s4, three LOD003 findings | Novice cites “callback”. Target and expert cite “a `fetch()` call”. Only novice has a lower-priority LOD002 candidate. | Preserve the scheduling example. A short gloss of callback could help the novice. Inspect the fetch finding before editing: the primary persona already uses fetch and wants to predict execution order. Grouping target and expert by quote preserves the diagnostic, but their agreement does not establish a genuine knowledge gap. |
| Synthetic alias control, three LOD002 findings | Every reader cites “Therefore the old name still opens the file.” Every reader has the same missing proposition: the old name is an alias of the new name. | Supply that premise once before the conclusion. The author can act on the particular missing fact. |

**Proposed criterion.** For each surviving finding at the anchor, compare the rule, the knowledge item or prerequisite, and the evidence supporting the edit. For LOD003, agreement on the same concept can support a shared first-use gloss. For LOD002, require agreement on the missing proposition; the same quoted conclusion can depend on different premises. Prefer a canonical ID when available and retain the original quote, detail and related sentence IDs for inspection. Equivalent inflected forms can describe the same concept. Equal strings alone cannot establish equal reasons.

Recommend one edit only when the same action and its object cover every reader in the proposed group. Otherwise show evidence-specific groups and preserve the primary persona's goal. If the finding conflicts with the reader profile, ask the author to check the diagnosis before rewriting. A lower-priority or withdrawn finding for one reader cannot justify a recommendation for the whole audience. Missing evidence leaves the edit undecided.

Under this criterion the event-loop case has two evidence groups, neither of which supports a shared bridge. The alias control has one group and one specific bridge. This is a writer-rated comparison of one existing failure and one deliberately constructed positive control. It measures neither real-reader agreement nor the precision of automated equivalence matching. [English passage](../../examples/en/event-loop.md) · [Personas](../../examples/en/brainlint.yaml) · [Recorded extraction](../../examples/en/fixtures/event-loop.json)

## Reproduce offline

Run the CLI command in the issue and select matrix entry `sentence == "s4"`. For the control, run the following from the repository root with project dependencies installed. The helper computes actual decisions from the synthetic extraction.

```python
from tests.test_rule_decider import evaluate

readers = [
    {"id": p, "stereotype": "reader", "load_ceiling": 3, "informativeness_floor": 0}
    for p in ("novice", "target", "expert")
]
premise = {
    "concept": "alias",
    "proposition": "The old name is an alias of the new name.",
    "stated_in_text": False,
}
result = evaluate(
    [
        (
            "Therefore the old name still opens the file.",
            {"role": "claim", "prerequisites": [premise]},
        )
    ],
    overrides={"personas": readers},
)
print(result.diagnostics[0].metrics["evidence"])
print(result.summary["personas"]["matrix"])
```
