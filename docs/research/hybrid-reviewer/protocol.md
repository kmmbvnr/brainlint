# Protocol: Does a Brainlint reader trace improve an LLM reviewer? (#314)

Frozen before any live request. Research study only; no production changes. Authorized aggregate live spend ceiling: **USD 1.00** (recorded in [#314](https://github.com/kmmbvnr/brainlint/issues/314#issuecomment-7433452928)).

## Arms (one frozen trial per arm, zero tuning)

- **A (`cli`)**: Ordinary Brainlint CLI (`brainlint check`), current default config (`MIS001`, `LOD002`, `LOD003` enabled; experimental rules off). Reuses archived `#261` extractions on D9 ($0.00) and runs live `gpt-6-luna` (`extract-v5`) once per unique held-out passage.
- **B (`astra`)**: Standalone `gpt-6-astra` (`reasoning.effort: low`, `store: false`, `max_output_tokens: 450`) with the neutral reviewer prompt from `#252` (EN for EN, RU for RU): return first actionable `line`, `reason`, minimal `edit`, or abstain (`line: 0`, empty strings).
- **C (`astra_trace`)**: Same `gpt-6-astra` model, settings, and neutral prompt as B, plus the Brainlint per-reader trace for that reader (ordinary findings, open questions, and unstated premises/reader history with source lines/spans). The prompt explicitly states that the trace may be wrong and may be ignored.
- **D (`luna_trace`)**: Same as C, using `gpt-6-luna` (`reasoning.effort: low`, `store: false`, `max_output_tokens: 500`) — the cheapest model evaluated in `#236` — to test whether the Brainlint trace lets a cheap reviewer match standalone `gpt-6-astra` (B).

## Materials (scored separately)

1. **Held-out fresh panel** (`heldout.json`, 4 CC0 EN/RU passage families never used in development × positive/control × novice/expert = **16 readings**):
   - EN-1 (`stepper`): Photolithography thermal-drift overlay shift (missing causal bridge vs intact bridge).
   - EN-2 (`bilge`): Marine bilge check-valve maintenance (undefined `duckbill baffle` before immediate action vs defined before action).
   - RU-1 (`siphon`): Калибровка манометра парового котла (пропущена предпосылка о водяном затворе в сифонной трубке vs объяснена заранее).
   - RU-2 (`caliper`): Настройка дискового тормоза велосипеда (необъяснённый термин «калипер» до инструкции vs объяснён заранее).
2. **D9 known regression set** (12 complete Markdown documents, 34 frozen marks from `#261`/`#296`, scored separately from held-out).

## Masked scoring and metrics

All four arms' first suggestions (or abstentions) per reading are emitted to `masked-cards.json` in randomized order with opaque labels (`card_1`..`card_4`), keeping `mask-key.json` separate. Masked scores (`masked-scores.json`) are locked with SHA-256 before unmasking.

Per reading, score:
- `first_useful_edit`: flags the genuine first difficulty at the right location with an actionable, grounded edit.
- `unwarranted_edit`: proposes an edit where silence is warranted (intact control or expert who already knows the concept/mechanism).
- `justified_silence`: abstains (`line == 0`) where silence is warranted.
- `harmful_advice`: proposes a harmful edit or rationalizes an unsupported claim (#258).

Report pairwise preferences (**C vs B**, **C vs A**, **D vs B**), total cost (including the Brainlint lint step for C and D), and latency per arm.
