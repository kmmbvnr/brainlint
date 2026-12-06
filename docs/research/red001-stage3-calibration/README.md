# #385 Study: `RED001` Stage 3 Threshold Calibration (`0.50 → 0.30`) — Closed Without Shipping

**Issue**: [#385](https://github.com/kmmbvnr/brainlint/issues/385) · **Total live spend**: **`$0.3069`** (within the `$0.70` cap) · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Production outcome**: **Threshold change reverted; closed as negative result because pure threshold tuning cannot guarantee `0` harmful cuts.**

## 1. Setup

- **Hypothesis**: Move `RED001`'s Stage 3 `genuine_blocker` floor from `gate_covered` (`0.50`) to `gate_blocker` (`0.30`, matching `LOD002`/`LOD003`/`REF001`) while keeping `RED002` at `0.50` and Stage 1 at `0.70`.
- **Offline check on `#381` archives (`$0`)**: Increased golden `RED001` hits from `2/18 → 5/18` (`+3`) with `0` new golden FPs and `0` warnings across all 12 D9 documents (`0` harmful cuts on D9).
- **Fresh sealed panel**: 8 distinct non-mirrored EN/RU topics (`4 EN + 4 RU`, zero overlap with `#382` or prior studies) covering genuine empty filler/paraphrase and all 5 protected control classes (`lookup_table_entries`, `provenance_line`, `recap_before_new_step`, `expert_boring_novice_needed_bridge`, `removal_breaks_later_reference`) across `novice`, `target`, and `expert` personas (`24` cases).

## 2. Sealed Panel Results (`k=3` CLI vs Standalone Baselines)

| Arm / View | Pos recall (`/8`) | Clean-ctrl silence (`/8`) | Expert silence (`/8`) | Helpful share | Harmful cuts | Cost (USD) | Mean latency (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE (`floor=0.50`, whole CLI, `k=3`)** | `5.00 ± 0.00` (62.5%) | `5.33 ± 0.58` | **`8.00 ± 0.00`** | `58.3% ± 7.2%` | **`1.00 ± 0.00` ❌** | `$0.0137` | `4.46 ± 0.71` |
| **BEFORE (`floor=0.50`, `RED001` only, `k=3`)** | `5.00 ± 0.00` (62.5%) | `7.00 ± 0.00` | **`8.00 ± 0.00`** | `83.3% ± 0.0%` | **`1.00 ± 0.00` ❌** | (same) | (same) |
| **AFTER (`floor=0.30`, whole CLI, `k=3`)** | **`6.33 ± 0.58` (79.2%)** | `5.33 ± 0.58` | **`8.00 ± 0.00`** | **`67.8% ± 1.9%`** | **`0.67 ± 0.58` ❌** | `$0.0137` | `4.13 ± 0.15` |
| **AFTER (`floor=0.30`, `RED001` only, `k=3`)** | **`6.33 ± 0.58` (79.2%)** | `7.33 ± 0.58` | **`8.00 ± 0.00`** | **`90.5% ± 8.3%`** | **`0.67 ± 0.58` ❌** | (same) | (same) |
| Standalone `gpt-6-astra` (low, `k=1`) | `7 / 8` (87.5%) | `2 / 8` | `2 / 8` | `35.0%` | 0 cuts (12 noisy control edits) | `$0.2215` | `4.61` |
| Standalone `gpt-6-luna` (low, `k=1`) | `4 / 8` (50.0%) | `0 / 8` | `0 / 8` | `16.7%` | 0 cuts (16 noisy control edits) | `$0.0033` | `2.50` |

## 3. Why `#385` Failed the Hard Gate (`0` Harmful Cuts)

- Although lowering `RED001` Stage 3 floor from `0.50 → 0.30` improved recall (`+1.33/8`, golden `2 → 5/18`), helpful share (`58.3% → 67.8%`), and kept `100%` silence on lookup lists, recaps, novice-needed bridges, later-reference dependencies, and experts, **BOTH `0.50` (`3/3` passes) and `0.30` (`2/3` passes) emitted a harmful cut on `ru-cal-lookup__control__target` L9**:
  > `«Основание: внутренний санитарный регламент кухни № 4-С от 12.03.2026.»` — *«Ссылка на регламент не помогает быстро выбрать цвет доски… Правка: Удалить это предложение.»*
- **Stage 1 / Stage 3 attribution**:
  - `BEFORE (0.50)`: Stage 1 `RED001 = 0.74–0.93`, Stage 3 `genuine_blocker = 0.89, 0.79, 0.94`.
  - `AFTER (0.30)`: Stage 1 `RED001 = 0.74`, Stage 3 `genuine_blocker = 0.64, (Stage 2 abstained in P2), 0.88`.
- **Root cause**: `STAGE3_RELEVANCE_PREDICATES["genuine_blocker"]` in `src/brainlint/reader_decider.py` conflates `RED001` (empty filler / repetition) and `RED002` (off-goal material) into one predicate (`"empty filler (RED001) or clearly irrelevant/off-goal material (RED002) that distracts from their task"`). Whenever a reader's stated goal is narrow (e.g. "pick the right board color quickly"), concrete provenance/citation metadata scores `0.64–0.94` as "off-goal" and triggers a deletion recommendation under `RED001`.

## 4. Conclusion

1. **Pure threshold calibration (`0.50 → 0.30`) cannot fix this**: even raising the threshold above `0.85` would still let `0.89`/`0.94` through while destroying recall. Therefore the threshold edit is reverted and `#385` is closed without production code changes.
2. **Pre-existing `RED001` risk exposed**: Because the harmful provenance deletion happens even on current `main` (`0.50`, `3/3` passes), any future fix for `RED001` must first **decouple `RED001` from `RED002`** (explicitly restricting `RED001` to zero-information filler/repetition — never concrete source/provenance metadata or off-goal facts) or downgrade `RED001`'s default severity to `info` per `#382`'s decision matrix.
