# Does a per-reader relation ledger outperform flat state?

On a frozen 24-reading bilingual panel (8 known regressions from `#289`, `#296/#302`, `#278`, and `#329`, plus 16 fresh held-out EN/RU readings), a small typed per-reader relation ledger scored **24/24** on first actionable edit or warranted silence with **0** downstream wrong connections, **7/7** verified repair links, **7/7** safe-relocation judgments, **6/6** exact earlier span citations, and **0/2** false `RED001` alarms on new relations among known words. By contrast, a flat single-predicate ledger scored **10/24** (3 downstream wrong connections, 3/7 repair links, 2/7 safe relocations, 0/6 citations, 2/2 `RED001` false alarms) and ordinary Brainlint CLI scored **7/24** with experimental rules enabled (**10/24** under shipped defaults, with 6 downstream wrong connections and 0/6 citations).

**Scope and limitation.** This offline study isolates **state representation** using supplied structured relation tuples `(predicate, participants, direction, polarity, condition, value_unit)` and `relocation_safe` annotations. It does **not** measure automatic LLM extraction of those fields from raw prose. As [#265](../reader-ablation/public-d9.md) showed, automatic structured state extraction currently fails at the host-ID transport boundary (873/1,056 positions in E). No production code or default rules were changed. [Protocol](protocol.md) · [Frozen panel](panel.json) · [Results JSON](results.json) · [Ledger implementation](ledger.py)

## Comparison across all 24 readings (known regressions vs held-out)

### Combined (24 readings)

| Arm | First edit / silence | Downstream wrong | Repair link | Safe relocation | Earlier span cited | RED001 FP (new relation) | Spend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ordinary_cli` (all 10 rules) | 7/24 | 6 | 5/7 | 4/7 | 0/6 | 2/2 | $0.00 |
| `ordinary_cli_defaults` (3 rules) | 10/24 | 6 | 5/7 | 4/7 | 0/6 | 0/2 (off) | $0.00 |
| `single_predicate` (flat ledger) | 10/24 | 3 | 3/7 | 2/7 | 0/6 | 2/2 | $0.00 |
| `relation_ledger` (typed per-reader) | **24/24** | **0** | **7/7** | **7/7** | **6/6** | **0/2** | $0.00 |

### Known regressions (8 readings: `#289`, `#296/#302`, `#278`, `#329`)

| Arm | First edit / silence | Downstream wrong | Repair link | Safe relocation | Earlier span cited |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ordinary_cli` (all 10 rules) | 2/8 | 2 | 3/4 | 2/4 | 0/1 |
| `ordinary_cli_defaults` (3 rules) | 2/8 | 2 | 3/4 | 2/4 | 0/1 |
| `single_predicate` | 3/8 | 0 | 2/4 | 1/4 | 0/1 |
| `relation_ledger` | **8/8** | **0** | **4/4** | **4/4** | **1/1** |

### Fresh held-out families (16 readings: 6 EN/RU paired families)

| Arm | First edit / silence | Downstream wrong | Repair link | Safe relocation | Earlier span cited | RED001 FP (new relation) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ordinary_cli` (all 10 rules) | 5/16 | 4 | 2/3 | 2/3 | 0/5 | 2/2 |
| `ordinary_cli_defaults` (3 rules) | 8/16 | 4 | 2/3 | 2/3 | 0/5 | 0/2 (off) |
| `single_predicate` | 7/16 | 3 | 1/3 | 1/3 | 0/5 | 2/2 |
| `relation_ledger` | **16/16** | **0** | **3/3** | **3/3** | **5/5** | **0/2** |

## Why a single predicate is insufficient

1. **Direction, polarity, condition, and value/unit flips**: `single_predicate` matches unordered `(predicate, participants)` and therefore falsely licenses reversed causal links (`Breaker B trips Breaker A` vs `A trips B`, EN & RU), negated mechanisms (`Заслонка не закрывается` vs `закрывается`), wrong-value ferry repairs (`six hours` vs `one hour` in `#289`), and genuine counterexamples (`never disabled the sensor`).
2. **Link correctness vs relocation safety (`#296`/`#302`)**: On `reg-296-ordered-procedure-en`, both `ordinary_cli` and `single_predicate` propose moving step 2 out of an ordered procedure. Separating `link_verified` from `relocation_authorized` lets the ledger cite the later explanation (`cite_repair_no_move`) without breaking procedural order.
3. **Local partial understanding and duplicate suppression**: On `held-partial-understanding-{en,ru}`, an unblocked capacity fact (`40 liters`) enters the reader's accepted ledger locally and supports `s2`, while the blocked drain inference at `s1` suppresses a duplicate warning at `s3`.
4. **Opaque local mappings and argument order (`#329`)**: On J230/J587 and fresh opaque tokens (`kx-7`/`mr-4`, `бк-7`/`мр-4`), tracking per-token bindings with source sentence IDs flips acceptance when order or operation changes, abstains when a mapping is absent, keeps earlier prefix decisions immutable when a mapping appears late, and cites the exact earlier mapping span (`s1`) on all 6/6 applicable cases.
5. **Author question vs per-reader need (`#278`)**: Keeping the common text record separate from personal open needs preserves unanswered author questions (`author_open_questions`) while leaving an operator who already knows the command quiet (`reader_open_questions = []`) and pointing a `why` reader directly to the missing causal explanation (`s2`).
6. **`RED001` on new relations among known words**: Both `ordinary_cli` (with `RED001` enabled) and `single_predicate` flag sentences combining two known concepts (`level >= 2`) into a new directed relation (`Every extra index slows each write.` / `Каждый лишний индекс замедляет запись.`) because concept load is zero. Checking whether the asserted directed relation is new to the reader's ledger eliminates both false alarms (`0/2`).

## Human validation design (exploratory, zero outreach)

Actual reader validation follows the blinded protocol delivered in `qa/reader-pilot/` (#282, PR #287): 5–10 consenting novice and experienced readers across 3–4 unfamiliar articles, recording first rereading/difficulty location, reason, optional later repair, and mechanism retell before showing any linter output. Agreement, unflagged difficulties, and false alarms are scored separately. Human participant count is **0**; no outreach occurred and no participant data was invented.

## Recommendation for PM

Keep production code unchanged for now. The typed relation ledger clearly beats both current state and a flat single-predicate check on every relational contrast when structured relations are available, **but** its real-world value depends on whether automatic extraction can supply accurate, host-bound `(participants, direction, polarity, condition, value_unit)` tuples and `relocation_safe` flags without the sentence-ID transport errors measured in `#265`. Next step if prioritized: run a small prospective extraction-accuracy pilot on fresh EN/RU passages before wiring any relation ledger into `src/brainlint/`.

## Reproduce offline

```sh
PYTHONPATH=src:docs/research/relation-ledger .venv/bin/python docs/research/relation-ledger/replay.py
```
