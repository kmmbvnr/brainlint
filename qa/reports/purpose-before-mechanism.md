# Does this mechanism serve the stated purpose?

**Integrated verdict.** Accept the study at 8f7d17e. Defer the production change. The README still gets an unnecessary warning, but both attempted fixes suppressed valid warnings when the mechanism could not serve the stated purpose. The writer should keep the README opening. [Open product bug #168](https://github.com/kmmbvnr/brainlint/issues/168)

On first candidate 60da7fb, the full recorded README replay removed the erroneous QUD001 at 3:89 and preserved the other 14 diagnostics. All six independently frozen controls passed. Two additional controls with the same actor **and** object exposed a missing warning in both languages. I sent them for rework separately from the six-case count.

## Reading the README

A writer arrives wanting to find a sentence that loses the reader. The first sentence states that exact purpose. The next sentence explains how Brainlint follows the text one sentence at a time. Asking the writer to add the purpose again would repeat the opening. Keeping both sentences preserves what a new reader needs. This is a QA reading judgment.

I used the full English README at db9d949 (SHA-256 cfca01248e778e0dffcdcf55650d01c3bf6878f7bef3e08133c1bc4c153b6ceb) and all 63 actual extract-v3 responses from #160. Before the candidate, the CLI produced 15 diagnostics. The preserved 14 matched in source, coordinates, message, supporting metrics and order. The independent texts below use supplied extraction evidence and the built-in reader.

## Independent procedure

The reader is a filing clerk who knows numbers and storage boxes. Both versions explain that the page checker compares printed page numbers with a consecutive-number list. In Russian it compares printed page numbers with a number sequence. I kept each mechanism fixed while changing the preceding claim. [Frozen reading](https://github.com/kmmbvnr/brainlint/issues/186#issuecomment-7416690328)

| Preceding claim | First candidate, EN and RU |
|---|---|
| The checker helps find a missing page in a stack. | Quiet in both. Comparing page numbers lets the reader find the missing page. |
| The same checker helps choose a storage box for a stack. | QUD001 at 5:1 in both. No link explains why comparing numbers helps choose the box. |
| The checker is on the desk. | QUD001 at 5:1 in both. The clerk still needs a reason to follow this mechanism. |
| The checker helps choose the ink color for the printed numbers. | Additional probe: silent in both. The extracted actor and page numbers match but sequence comparison cannot select an ink color. |

On the unrelated case, I tried replacing the stated storage goal with finding a missing page. This makes the mechanism relevant and removes the warning. A writer who actually meant to teach storage should instead explain the box-selection mechanism. The neutral case benefits from the same missing-page purpose.

On revised dd5f032, all six frozen cases and both ink-color cases passed. The PM’s independent scanner control also kept the warning for translation and removed it for weighing an overweight card. A separate transfer case still failed in both languages: “The page checker helps you find a missing signature on a page.” The same number comparison detects a missing page, but it cannot establish whether a page was signed. The candidate suppressed both warnings. This limits the result to the tested phrases and prevents a general production recommendation.

On study head dfff230 and merged 8f7d17e I repeated the actual README replay and independent controls. The complete array returned to all 15 baseline diagnostics with identical messages, locations, metrics and order. The two genuine missing-page purposes still receive an unnecessary warning, and all four frozen unrelated or absent purposes retain their justified warning. Ink-color and signature warnings returned in both languages. The study’s own 25-case command reports 18 matches and exits 1. Its seven remaining mismatches document the limit of current behavior.

The ten texts and exact fixtures are in qa/samples/purpose-before-mechanism/cases.json. Run each using `brainlint check passage.md --backend replay --fixtures fixture.json --lang en --format json`, replacing the language with ru for Russian. For a compatible local #160 recording, run `BRAINLINT_OFFLINE=1 brainlint check final.md --lang en --backend replay --fixtures final-record.json --format json`.
