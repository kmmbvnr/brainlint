# Prompt replacement pilot · #422

Before collection freeze six new complete source guides (three per language),
role, goal, original wording, candidate, short probes and two independent
AI readers' first marks. No hidden belief on the guides. Convenience sample,
not release validation. Each approach gets one fresh run per guide.

- P / Q use the exact #475 plain / focused prompts and numbered input.
- A / B paste #477's original header, full unnumbered guide and 0A / 0B.
- C uses the same header with candidate.txt. It broadens checks to task
  decisions and explicitly searches for evidence against each concern.
- L uses the shipped Luna CLI via the #464 recording wrapper adapted for
  RST and role-only background. It compares complete workflows. The model,
  parser, reader representation and output rules differ from Astra.
- One positive challenge and one contrast per single check, plus the
  multi-reader bonus. Qualitative smoke tests only. Review the two outputs
  together. No extrapolation from controls to long documents.

Astra low effort, 7,000 output tokens including reasoning per guide,
1,500 per short test. No retries of generated answers. At most $18 Astra
and $5 CLI under repository rates counting cached input at full price.
No billing estimate for host agent sessions. Record incomplete runs.

After collection, remove method labels, shuffle individual findings, preserve
the diagnosis and instruction. Both original readers independently match to
one of their own pre-run needs or zero and vote on useful and harmful action.
A useful action must be grounded, relevant, actionable and safe. Harm means
a misleading change, an invented fact or loss of a necessary condition.
Recognizable writing or output formats may weaken masking. Give one hit per
original need, requiring both useful votes and no harm. Score recall for each
reader then average readers and documents equally (empty key gives zero).
Blank or incomplete outputs earn zero hits. Report raw useful share, matches
without action filtering, disagreements, confirmed harm and whether quoted
text can be found literally. CLI locations are separate from quote checks.
This is a descriptive screen. Prefer C for general review only if its mean
useful recall and pooled useful share both meet or exceed A and B, with no
joint harm and complete answers. Report P, Q and L alongside even on failure.
No claims of equivalence, cold-start reliability or human outcomes.
