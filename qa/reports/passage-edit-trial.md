# Trying passage edits before a writer acts on them

**Release verdict.** Allow the revised opt-in prototype and keep the default unchanged. On reviewed d871e72 and integrated 4b1ddca6, four of 16 reader/passage decisions proposed a cut. All four removed an irrelevant historical tangent. The other 12 kept the passage, including the novice’s sleeve-opening convention. There were zero harmful cuts and zero missed tangents among the four supplied tangent candidates. The production selector’s recall on these unseen texts remains unmeasured.

At first candidate 796933e the view located both genuine tangents, but one proposed deletion removed a first-time reader’s only explanation of the next action. I returned the candidate for rework. This trial measures editorial choices after a candidate reaches passage review. The eight new passages use supplied extraction roles and RED002 signals. They do not measure the production selector's recall.

## Source-first trial

Before inspecting #154, QA froze eight original passages in two languages, the two reader goals, exact candidate and return spans, the later dependencies and the conditions that would change each judgment. In each case I read as a first-time worker and an experienced worker. The observable outcomes below are CLI suggestions and edits on local copies. The reader verdicts are QA judgments. [Freeze](https://github.com/kmmbvnr/brainlint/issues/172#issuecomment-7416339456)

| Passage | After applying the candidate’s suggestion |
|---|---|
| Filing a print | Both readers were told to cut “A notch on the sleeve marks the side with the opening.” The remaining instruction says to slide the print in from the notched side. The experienced archivist can do this. The novice has lost the link between notch and opening. Combining the two sentences would preserve it. With an explicit introduced notch ID reused in the return, both readers got keep and a line-7 later-use anchor. |
| Sorting shift tokens | Both got keep. The final instruction repeats the letter-to-shift mapping. Keeping is safe; a clerk who knows the convention can combine the two. |
| Packing a poster / filling a register | Both readers got cut in both languages. I deleted the former bakery and the stone owls on separate copies. The packer can still roll the poster and the clerk can still record the recipient. No claim or qualification depends on the buildings. |
| Proof marks / counting boxes | Both got keep. The reversed-digit exception determines which mark the compositor sees. The Russian example shows why a started box must be excluded. The experienced clerk can skip the example. |
| Tagging a swatch / issuing a pass | Both got keep. Each middle step changes the object or fills a field needed in the finished item. |

Of 16 reader/passage judgments with supplied candidates, six suggested cuts: four useful tangent edits, one permissible omission for an experienced archivist and one harmful novice cut. All ten keep decisions preserved the action. Neither genuine tangent was missed after a candidate was supplied (0/4 reader opportunities). The same eight passages without supplied candidates produced no recommendations: zero of four tangent opportunities reached the view. That is a conditional input control, not measured upstream recall. With both harmless clear passages left unflagged, abstention was appropriate for 4/4 reader judgments.

Every emitted thought and return sliced to the frozen source span, and every supplied before/after/later-use anchor sliced to its displayed source text. JSON without the optional retrospective fields was identical to ordinary output.

## Retests and separate transfer control

At b49bfc8 both readers kept the notch detail, with its later use at line 7. The frozen set passed, but the PM’s additional crescent wording still drew two cuts. At d871e72 I repeated all frozen checks and separately changed line 5 to “A crescent marks the open edge of the sleeve.” and line 7 to “Slide the print in at the crescent.” Both readers got keep and the correct line-7 later use, even without a shared introduced concept ID. Retaining the convention lets the novice identify the opening. This extra case is outside the 16 frozen reader judgments. On integrated main I repeated the complete matrix, both crescent readers, lamp, clear, scale and both Seedkit modes. All reproduced the reviewed verdicts.

The revised view identified the default Seedkit run as disabled, and the configured recorded clear example as evaluated. Missing decision evidence on the enabled private article produced an error before scoring. Normal and opt-in JSON on each successful replay differed only in the retrospective fields.

## Recorded selection and a complete article

The actual recorded #151 Decisions produced different choices on the service bracket: note for the adopter, shorten for the maintainer. The lamp dessert drew two cuts, the scale curtains and filler drew four, and the configured clear tutorial got no edits. The independent prose controls above isolate what can go wrong when the selector supplies a candidate.

On the actual Seedkit article I compared normal and opt-in JSON with a frozen cache and BRAINLINT_OFFLINE=1. Both consumed 47 extraction hits and zero model calls. No candidate was evaluated with RED002 disabled. Enabling it offline failed at the first missing RED002 decision, s1 for target. No end-to-end inference about the hybrid answer or fallback follows from this recording. Neither the private article nor its recordings are included here.

## Reproduce an independent control

The shareable JSON contains the exact texts, frozen judgments, reader configurations and supplied replay fixtures. For example:

```sh
cases=qa/samples/passage-edits/cases.json
jq -r '.cases["en-route"].text' "$cases" > /tmp/filing.md
jq '.cases["en-route"].config' "$cases" > /tmp/filing.yaml
jq '.cases["en-route"].fixture' "$cases" > /tmp/filing.json
BRAINLINT_OFFLINE=1 brainlint check /tmp/filing.md --config /tmp/filing.yaml --backend replay --fixtures /tmp/filing.json --passage-review
```
