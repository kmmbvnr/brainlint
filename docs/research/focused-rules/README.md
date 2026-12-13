# #458 Split calls or joint review?

[Protocol](protocol.md) · [All tables](tables.md) · [Issue](https://github.com/kmmbvnr/brainlint/issues/458)

## Choice for #422

Start with joint candidate review of references and explicit belief
clashes. Retain separate evidence and verification for each. Run no
belief check without a supplied belief. Test the existing Luna verification gate on
fresh misconceptions before paying for an Astra replacement. Use joint
Luna for reference candidates. Keep joint Astra as the challenger when
a supplied misconception is in play. This conditional choice is an engineering
hypothesis. We did not run the resulting router. No route qualifies
as a replacement under #437.

### REF001

Joint Luna delivered 18–21 useful reference edits on 24 positives.
Running both rules separately gave 10–16. The pessimistic paired
difference was −45.8 points (−70.8 to −20.8, six topic losses, two
ties, p = 0.03125). Even the favorable point estimate was −8.3,
with an interval from −37.5 to +20.8. The split route made two harmful
edits and raised ten alerts on 24 informed controls. Joint Luna had
zero confirmed harms here but still raised one alert on 24 supplied
controls and three on 24 informed ones. On the agreed subset joint
Luna and both Astra routes reached 18/18, with 2, 5 and 5 control
alerts respectively on 45 settled controls.

Both Astra routes scored 18–24 useful with five alerts on supplied
controls and zero on informed controls. No advantage is established
for doubling requests. In the CLI, eight of 13 harmful edits on the
reference documents were REF001, three LOD003 and two LOD002.
The CLI had 20 exact target hits but only 8–11 useful repairs.

### Where the CLI loses a finding

[Exploratory replay](trace458.py) at the target on 24 positives per rule

| Rule | Passed screen | Judge proposed | Delivered |
|---|---|---|---|
| MIS001 | 18 | 18 | 4 |
| REF001 | 21 | 20 | 20 |

The final gate removes 14 proposed misconception warnings. Thirteen of
those fell below 0.50 on genuine_blocker. Applying the existing 0.30
floor for references as a diagnostic would admit seven more with every
other check satisfied. Neither of two candidate controls would survive.
This is a sensitivity analysis on exposed data. It does not establish
safe advice or justify selecting a threshold. Test independently before
any change. Two of four delivered warnings were harmful. As in
[#451](../repair-contract/README.md), ask for missing evidence before
inserting an unsupported policy.

### MIS001

Luna split increased exact hits from 22 to 24 but both routes produced
only five confirmed useful edits. Paired dispute bounds for the benefit
were −16.7 to +8.3 points. Among 16 split-route harms, 14 were MIS001
and two were REF001. Joint Astra found 21 targets and produced 14–15
useful repairs versus 23 and 11–12 split. Joint still made six harmful
suggestions, split eleven. Even an apparently natural correction can
overstate the facts. Freedom to sit in an empty seat does not establish
every detail of a theatre's reservation policy. Verify scope before
turning a correction into prose.

The CLI had four exact hits and two useful on this synthetic panel.
[#424](../d9-direct-vs-iterative/README.md) instead found more helpful
misconception warnings in the CLI than in a five-rule direct arm on
D9. This experiment tests two rule scopes on short readings. It does
not resolve long-document persistence, repeated correction or the
effect of a five-rule prompt. [#409](../stage2-per-rule/README.md)
also found no benefit from isolated calls in a different pipeline.

## Methods and caveats

Each of 16 topics has a positive, a first-line correction or anchor and
a profile control. The latter removes the misconception or supplies
referent knowledge, with no general expert claim. The CLI structurally
disables MIS001 when no belief exists. Direct prompts tell the model
to stay silent in that case. Supplied beliefs are never evidence.
Every direct route sees the same two sentences. The target is the last
line, so no future explanation can affect it. Earlier advice may use
hindsight. Each focused route runs both passes on all texts, combining
in line order and charging both. This isolates rule scope within each
model, including schema restriction and two generation budgets.

Two independent blinded AI judges matched 48/48 and 44/48 first readings,
agreeing on 44. Both matched all eight misconception and six of eight
reference positives. One considered the visitor list and earlier weight
recoverable. Two profile controls were also disputed. We retained all
four, reporting the consensual slice separately. The smaller slice has
insufficient coverage for promotion. Each judge reviewed 237 distinct
masked proposals grouped by 33 passage and reader contexts. Equivalent
edits could share notes. AI judgments of unsupported claims need human
calibration. In the photography example adding “also” to a correction
changed the verdict from useful to harmful by implying permission for
another category. A single word can affect this interpretation.
No recruitment or tuning.

The #434 structural screens peaked at 68.75%. Combined shuffled scores
at least as high out of 300 were 200, 178 and 178 (MIS001 EN, RU,
pooled), and 78, 282 and 81 (REF001). Fixed line and order were
not exposed as keys. The same target occurs on all three variants.
Neither the presence of a belief nor its absence alone tests general
reader simulation. The full 1,008 jobs used 1,319 requests, costing
an estimated upper $2.300906 against $18. No failures. The tables show
each task separately, including first useful rank and stable presence
or absence. Precision credits only the intended exact need, once.
No time or cost savings can override harm or control failures.

## Offline reconstruction

Run in this directory on a clean checkout

```sh
export PYTHONPATH=../../..:../../../src BRAINLINT_OFFLINE=1
python focused458.py
python archive458.py
python trace458.py
python score458.py --pack
python score458.py --score
python report458.py > raw/tables.md
diff -u tables.md raw/tables.md
python -m pytest -q test_focus458.py
```
