# Blind paired editing with the published beta

Issue [#246](https://github.com/kmmbvnr/brainlint/issues/246) asks whether adding ordinary diagnostics helps an editor make a better revision for a particular reader. Each of four passages has two profile-specific pairs. The spring and pendulum examples are outside the scored set.

## Inputs and provenance

Brainlint research (Codex, GPT-6 family, exact variant unavailable) authored four original Russian five-sentence teaching passages on 2026-12-05 local time. The authoring instruction reconstructed from the task was to write a short original Russian demonstration based on a fresh section, preserve its reasoning and rhetorical question, and avoid reproducing lecture wording. These are research-authored inputs, not Feynman prose or a published translation. The original inputs are project material released under CC0-1.0. The cited English lectures are copyrighted by Caltech, Michael A. Gottlieb and Rudolf Pfeiffer. Their text and the Astra revisions are excluded from public artifacts.

| Input | Official source and boundary | Russian input SHA-256 |
|---|---|---|
| Orbit | [Vol. I §7–2](https://www.feynmanlectures.caltech.edu/I_07.html#Ch7-S2), second law, from the two equal-time observations to Fig. 7–2; excludes the third law | b5d563a360e4bda87fe934b3e5a46aa52e2178608f75f4febc927b10f251c277 |
| Waves | [Vol. I §30–1](https://www.feynmanlectures.caltech.edu/I_30.html#Ch30-S1), in-phase peak after Eq. 30.3, before the first minimum | 822e62506b70e22c87d5d4621d0bdef28fdb15a69e30992bf73167e7301c65de |
| Gas | [Vol. I §40–1](https://www.feynmanlectures.caltech.edu/I_40.html#Ch40-S1), isothermal ideal gas, Fig. 40–1 through force balance, before integrating the density equation | c3a8b144d7c08aa018d5977ef0638308f25d0ad859c5c8568f7f1f5654dfba49 |
| Screw | [Vol. I §4–2](https://www.feynmanlectures.caltech.edu/I_04.html#Ch4-S2), screw jack at Fig. 4–5 and the distance/work comparison | 638f7e2574a7736e82b84598bf30123d8978bedadfd9a83e49a66a4d6a72f48b |

The novice knows elementary ratios, lengths, areas and forces. The physics graduate can reconstruct short arguments involving the four physical laws. The editor sees the same profile description in each arm. Brainlint uses one primary reader per run, load ceiling 3, informativeness floor 0.2 and a goal of explaining the demonstration. The graduate has level 3 for the passage vocabulary. The novice has level 2 for radius, force, pressure and temperature where applicable, and level 0 for the other passage concepts. The profiles file hash is d5f8e5155d67dc01021741fa38f0d6657a83ac5af0bf9c7ee9f7bb345f3e5aa7.

## Pairing and judgment

QA independently froze the reasoning chain, physical constraints, question or demonstration to preserve, first novice gap and graduate prior for all four inputs before editing (2026-12-04 19:19:31 UTC, SHA-256 9b6b5e5a8f0e703da2a2a875905390d8b68fea746eeff4d7d6e3b62c7ebe8742). One independent call per arm uses the same passage, profile, system prompt and output budget. The treatment appends the frozen ordinary author-facing diagnostic text, substituting just the filename for the private path. Pair order is shuffled; the treatment is A four times and B four times in randomized positions. QA sees passages, profiles and both texts under neutral letters. An incomplete response is unavailable and stays in the sample. No retries or revision rounds.

Published wheel SHA-256 1c1a2448eb80dd2c64973a8a51e340c8d8b628b0cd416f1fa7e4e29e9eb4e350, version 0.1.0b1. Extraction uses gpt-6-luna, effort none, up to 1400 output tokens, with an initially empty shared cache. Editing uses gpt-6-astra, effort low, up to 560 output tokens including reasoning. Both use the standard Responses service tier, store false and default sampling. A persistent ledger reserves funds before each call under the aggregate $1 cap. Each treatment bears its actual report generation time and incremental cost. The second profile can reuse extraction cache entries. [Published release](https://pypi.org/project/brainlint/0.1.0b1/) · [API rates](https://developers.openai.com/api/docs/pricing)

The editor system prompt was identical across all 16 planned requests:

> Отредактируйте этот короткий отрывок для указанного читателя. Сохраните физическую точность, ход демонстрации, вопросы и голос автора. Меняйте только то, что поможет этому читателю понять рассуждение. Верните только готовый русский текст. Если приложены замечания, проверьте их по тексту и используйте по своему усмотрению.

QA judges each edit on factual accuracy, first gap, new error, gratuitous definition and lost pedagogical move. A material error outweighs fluency. Ties and two unacceptable edits are allowed. Results describe editorial judgment for simulated profiles.
