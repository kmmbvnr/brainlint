# Paired advice on two public tutorials

On integrated 15083ef9, none of four readings produced a paired edit. The first advice inside each selected passage missed the frozen editorial judgment in all four. These are two purposively selected passages from public, AI-authored tutorials. The result measures this replay sample. It cannot estimate the frequency of paired advice in other articles.

| Recorded passage | First advice in the passage | Editorial verdict |
|---|---|---|
| Python event loop, both readers | QUD001 at 62 asks the writer to motivate blocking code. The first whole-article warning is at 5. | Keep the passage. The heading already identifies the problem and line 62 explains why other tasks stop. Adding another motivation before the contrasting sleep calls interrupts the demonstration. |
| TLS checks, novice | QUD001 at 48 asks for the purpose of the browser warning. The next advice at 50 asks why the certificate does not encrypt the traffic. The first whole-article warning is at 3. | The needed edit was at 45. Connect “chain of signatures” to the trusted root and explain why a website cannot vouch for itself. Moving a purpose statement before the failure consequence at 48 would leave that gap intact. Line 50 does address a separate misconception configured for this reader. |
| TLS checks, informed reader | Same first advice at 48. No warning at 45 or 50. | Silence at 45 was appropriate. The checklist already motivates the failure at 48. |

**Where the TLS edit disappeared.** At 45 the ordinary recording binds “цепочка подписей” to the existing certificate concept. It records an unstated prerequisite about signatures leading to a trusted authority, but its wording repeats the check. The decision trace contains an explanation event and zero candidate warnings at 45 for either reader. At Python line 62 both prerequisites are recorded as stated, and QUD001 is the only candidate. There were zero opportunities at these two anchors for the reporting change to combine definition and reasoning signals. Full-article JSON also had zero supplemental edits in four runs.

**Profiles and limits.** Novice runs use the original D9 configs and recordings. Informed runs keep the same article, observations and goal and remove the novice misconceptions. The supplied informed configs mark relevant concepts known. The records use dynamic IDs such as `new:thread`, while config overlays accept identifiers such as `thread`. The trace still reports incoming level zero for the recorded thread at 62. At TLS line 45 the stock novice has no explicit concept overlay. The informed config sets certificate, certificate_authority, certificate_contents and server_verification to level 3 and removes all three misconceptions. Neither certificate nor certificate_authority matches the recorded IDs new:certificate and new:certificate_authority exactly; neither config contains a separate chain-validation prior. The informed run therefore does not establish that Brainlint recognized the intended reader’s chain-validation knowledge. Silence there cannot be credited to a successful profile match. Existing D9 configs default to English diagnostic prose even for this Russian source. No new extraction calls or human observations were made.

**Supplied controls.** Separate bilingual CLI controls placed both explanations in separate sentences on physical line 3. Both edits appeared at line 1 and the supplemental spans selected only the definition (EN [48,97), RU [51,83)). With an unrelated theater definition and separate IDs, neither output linked it. A conflated ID in either language still invites comparison with the theater use. The qualifier avoids instructing the writer to relocate it, but following that comparison adds work and supplies no local definition. The controlled repairs establish rendering behavior only.

**Reproduce.** From a checkout of 15083ef9 extract the existing recordings and configs. Copy the two informed configs from this report into the extraction directory. Set `name` to `tutorial-event-loop-en-terra` or `tutorial-tls-handshake-ru-luna`. Use the archived config for the novice and the corresponding `*-informed.yaml` for the informed reader. Repeat with `--explain` and `--format json`.

```sh
mkdir -p /tmp/brainlint-334
tar -xf qa/reports/d9-evaluation/runtime.tar.gz -C /tmp/brainlint-334 configs records
uv run brainlint check "corpus/ai-docs/$name.md" --backend replay \
  --fixtures "/tmp/brainlint-334/records/$name.json" \
  --config "/tmp/brainlint-334/configs/$name.yaml"
```

The corpus sources, D9 archive and frozen judgments are in this repository. The original 24 supplied-control readings and subsequent same-line checks are documented on [#326](https://github.com/kmmbvnr/brainlint/issues/326#issuecomment-7431522611).

**Follow-up on reader identity (#338).** The original extraction requests for both tutorials had an empty registered vocabulary. Adding the informed overlay changed that vocabulary and the first request key, even when the YAML omitted a separate concept dictionary. Forcing the old canonical recording bypassed that check. The four earlier rows describe the messages displayed in that replay. Only the stock readings used observations matched to their extraction context. The informed rows cannot measure whether knowing the intended concepts improved advice. For a paired test, register the same concepts and watch list before recording, vary only mastery, and check the incoming level of the exact observed ID. [Cache-key and identity audit](../../../docs/research/profile-replay/README.md)
