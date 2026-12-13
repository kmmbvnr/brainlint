# Independent first reading and isolated deletion

Treat each document on its own terms. Read in order as the named reader with
the stated goal. Before assessing any cuts, record the first blocking sentence
(1-based, 0 for none, -1 uncertain). Then answer each question from the full
text or mark it unanswered. For every sentence, start from the original again
and mentally remove only that sentence. Would the remaining document still
work for this reader? Protect unique facts needed for this goal, caveats,
antecedents, sequence, evidence, useful examples, and motivation. A question
can matter even if every factual answer survives. Prefer uncertainty when
context permits multiple readings. Record what is safe, not what sounds nice.

Return an object keyed by opaque ID. Each value is an array
[first_block, answer1, answer2, labels, reason]. Use one label character
per sentence in original order. S means removal safe, P means protect,
U means uncertain. Give a concise rationale covering the main dependencies
and any lost motivation. Use the passage language. Preserve this ballot
before any model output is shown.
