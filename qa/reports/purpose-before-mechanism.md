# Does this mechanism serve the stated purpose?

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

The eight texts and exact fixtures are in qa/samples/purpose-before-mechanism/cases.json. Run each using `brainlint check passage.md --backend replay --fixtures fixture.json --lang en --format json`, replacing the language with ru for Russian. For a compatible local #160 recording, run `BRAINLINT_OFFLINE=1 brainlint check final.md --lang en --backend replay --fixtures final-record.json --format json`.
