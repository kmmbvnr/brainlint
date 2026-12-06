# #392 Study: Repeated Unexplained Metaphor & Shallow Lexical Grounding (`LOD002`) — Reverted & Closed

**Issue**: [#392](https://github.com/kmmbvnr/brainlint/issues/392) · **Decision**: **Reverted candidate prompt (`decide-v8`); kept `decide-v7` unchanged and closed `#392` with documented evidence** · **Pre-run SHA-256 lock**: [`pre-run.sha256`](pre-run.sha256) · **Live spend**: `$0.0025` (triage reproduction) + `$0.4532` (Phase A 4-arm sealed panel) = **`$0.4557`**.

## 1. Root-Cause Triage on Current `main` (`decide-v7`)

Reproducing `#392` (Run 2 with lexical echo «угрозы сжечь друг друга» vs Run 3 without echo) on current `main` (`decide-v7`, post-`#371`) showed two distinct effects:
1. **Partial mitigation already landed in `#371`**: lowering `LOD002_SCREEN_THRESHOLD` from `0.70` to `0.50` prevented the Stage 1 lexical-echo drop (`s5`: `0.82 -> 0.50`, `-0.32`; `s4`: `0.70 -> 0.51`) from silently gating out Stage 2 as it did in `0.1.0b2`.
2. **Stage 2 abstention on poetic/philosophical aphorism**: even when `s5` («С огнём нельзя спать — и не потому, что огонь девственник.») reaches Stage 2, `gpt-6-luna` abstains on it in both Run 2 and Run 3 (even with zero lexical echo).

## 2. Phase A — Pre-locked 4-Arm Sealed Panel (`$0.4532`, Blind Key 24/24)

To test the general D27 reading relation without tailoring to `#392`'s passage, we authored a fresh 8-topic EN/RU panel (4 EN + 4 RU, zero overlap with `#392`, diverse syntactic structures, shuffled `v1`–`v3` variants) with an independently blind-authored editorial key (**24/24 agreement**):
- **8 `repeated_unexplained_metaphor`** cases (paragraph 2 lexically echoes an unexplained figurative image from paragraph 1 and draws load-bearing conclusions from it) -> expect `LOD002` at L5.
- **8 `explained_metaphor_control`** cases (same image explicitly unpacked in plain prose) -> expect silence.
- **8 `decorative_clear_metaphor_control`** cases (vivid clear/extended metaphors with transparent reasoning; literary FP guardrail) -> expect silence.
- **8 `#376` positive recall cases** (regression guardrail across `LOD003`, `LOD002`, `MIS001`).

We tested a minimal, concise `decide-v8` candidate adding one `LOD002` repeated-metaphor clause to `STAGE1_PREDICATES["LOD002"]`, `STAGE2_SYSTEM`, and `STAGE3_PREDICATES["not_already_covered"]` (with explicit silence guardrail for clear/decorative metaphors):

| Arm | Repeated metaphor hit (`/8`, L5) | Exact `LOD002` (`/8`, L5) | Explained ctrl silence (`/8`) | Decorative ctrl silence (`/8`) | `#376` pos recall (`/8`) | Helpful share | Cost/pass |
|---|---:|---:|---:|---:|---:|---:|---:|
| **BEFORE (`decide-v7`, `k=3`)** | **`8.00 ± 0.00`** | `7.67 ± 0.58` | `7.33 ± 0.58` | `7.67 ± 0.58` | **`7.67 ± 0.58`** | **`57.4% ± 2.1%`** | `$0.0247` |
| **Candidate `decide-v8` (`k=3`)** | `8.00 ± 0.00` | `8.00 ± 0.00` | `7.33 ± 0.58` | `8.00 ± 0.00` | **`5.67 ± 0.58`** | **`48.3% ± 3.1%`** | `$0.0238` |
| Standalone `gpt-6-astra` (low, `k=1`)* | `4 / 8` (8/8 on L3∪L5) | — | `7 / 8` | `7 / 8` | `8 / 8` | `66.7%` | `$0.3032` |
| Standalone `gpt-6-luna` (low, `k=1`)* | `6 / 8` (8/8 on L3∪L5) | — | `2 / 8` | `3 / 8` | `6 / 8` | `44.4%` | `$0.0045` |

*\*Standalone models return only the first flagged line; on Russian repeated-metaphor cases `gpt-6-astra` flagged L3 (4/8) and L5 (4/8), and `gpt-6-luna` flagged L3 (2/8) and L5 (6/8) while emitting false positives on 11/16 clean metaphor controls (`5/16` silence).*

## 3. Why the Candidate Prompt Was Rejected and Reverted

1. **`decide-v7` already achieves 100% recall (`8.00/8`) on the general repeated-unexplained-metaphor relation** with **`15.00/16` (93.8%) clean-control silence** (`7.67/8` on decorative metaphors) and **`7.67/8` (95.8%) `#376` positive recall**.
2. **Adding even a single metaphor-specific `LOD002` bullet to `STAGE2_SYSTEM` wiped out literal technical `LOD002` recall on `#376`**:
   - `p376__en-dns-ttl__positive__novice` (`LOD002`): **`3/3 -> 0/3`** (`-100%`)
   - `p376__ru-battery-cold__positive__novice` (`LOD002`): **`3/3 -> 0/3`** (`-100%`)
   - Overall `#376` positive recall dropped **`7.67/8 -> 5.67/8`** (`-2.00` cases), and helpful share dropped **`57.4% -> 48.3%`** (`-9.1 pp`).
   - Mechanism: introducing a subcase-specific bullet for `LOD002` (`"when a claim ... depends on an unstated link hidden inside a figurative image"`) caused `gpt-6-luna` to narrow its working definition of `LOD002` toward figurative jumps and stop firing on ordinary literal causal gaps.

## 4. Conclusion & Residual Limitation

- **Reverted** all production edits in `src/brainlint/reader_decider.py` (`decide-v7` unchanged; zero fixture or baseline churn).
- **Documented residual miss (AGENTS.md / D27)**: on philosophical/literary aphorisms like `#392`'s original Russian passage, `gpt-6-luna` remains conservative in Stage 2 (abstaining even without lexical echo), and Stage 1 still exhibits lexical-echo damping (`0.82 -> 0.50`, though now above `#371`'s `0.50` screening floor). Pushing Stage 2 harder on figurative prose via prompt specialization causes severe collateral loss on literal technical `LOD002` bridges (`3/3 -> 0/3`), so we preserve the uncertainty and close `#392` rather than regressing core explanatory-prose recall.
