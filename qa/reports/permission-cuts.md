# Can the writer delete the permission sentence?

**Functional pass** on PR #206 at `fbd3776` and integrated main `21652bd`. Both produced the same writer-facing decisions. Baseline was `8b88c22`. **Editorial verdict:** accept the safer opt-in behavior. It prevented both fresh harmful cuts and missed both fresh useful edits. The writer received silence on all four targets.

| Evidence and unit | Baseline | Candidate and integrated |
| --- | --- | --- |
| Fresh EN/RU, two required signals | 2 harmful cuts | 2 abstentions |
| Fresh EN/RU, two removable histories | 2 useful cuts | 2 abstentions, both missed edits |
| Original Russian authorization, explicit and indirect references | Cut line 9 twice | Abstained twice at 9, kept both examples at 11 |
| Established harmless EN/RU asides, two readers each | 4 useful cuts | 4 useful cuts |

The first three rows and the established asides use supplied RED002 candidates. The fresh key was frozen before candidate inspection (SHA-256 `8cd57392c3c2ebd585114eb8e96489cda72da3de40e5de5296c9a5cb63f9b5c6`). The four original passages are QA-authored for this trial, CC0-1.0.

I applied the displayed cuts to separate copies. Without the bead, “When it reaches your hand” gives the usher no identifiable clearance signal. Removing the ribbon leaves the Russian attendant with “Увидев её” and no indication that admission has been authorized. Cutting the two commemorative details leaves the announced opening time intact. In the original Russian control, deleting line 9 turns the general authorization into one example of a supervisor signing. In the established asides the reader can still roll the poster and fill in the register after the cuts. These are simulated reader judgments.

Separately, actual recorded Decisions on lamp and scale retained six useful reader-level cuts across three sentences. Removing the dessert, curtain history or filler preserved the next instruction and its prerequisites on the edited copies. Lamp line 9 remained a note for the adopter and a shortening for the maintainer. The configured clear tutorial had no edit. Normal and opt-in JSON on these three articles matched after removing the two optional view fields.

Run the offline CLI replay with a fresh output directory. The script writes the inputs, matching fixtures and a copy for each proposed cut. Historical reproduction requires running this script with the target revision's src on PYTHONPATH.

```sh
BRAINLINT_OFFLINE=1 python qa/samples/permission-cuts/replay.py /tmp/brainlint-203-results
```
