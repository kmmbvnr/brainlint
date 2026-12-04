# Where readers stopped in 12 AI-written documents

In 12 documents I marked 34 places where the assigned reader would ask the author a
question. Nineteen needed a term explained. The most common practical problem was
that the reader could follow the procedure until a word determined what to inspect:
a web developer could check the certificate’s domain and expiry, for instance,
then had to ask what a “chain of signatures” was and where to inspect it.

## What was counted

I read each document in order using the corresponding stereotype, goal and beliefs in
[personas.yaml](../../corpus/ai-docs/personas.yaml), without adjustments. I treated the
guides as standalone documents about their pinned revisions. Code, headings, tables and
later explanations supplied context. I revisited provisional marks at section end and
kept one principal reason per passage. A question *I* would ask the author differs from
a question *the text opens* and leaves unanswered.

The [annotations](../../corpus/ai-docs/annotations/) contain each source line (1-based),
its verbatim sentence or list/table entry, the reader's question, and the proposed rule.
Every document also has a passage to preserve. Source, license and exact model for each
document are in the [manifest](../../corpus/ai-docs/manifest.yaml).
These counts describe one QA reading per document. They measure neither detector accuracy
nor differences in model quality. The models wrote different numbers and mixes of documents.

| Rule | English (6 docs) | Russian (6 docs) | gpt-6.2-astra (3 docs) | gpt-6.1-terra (4 docs) | gpt-6-luna (5 docs) | Total |
|---|---:|---:|---:|---:|---:|---:|
| LOD003 | 10 | 9 | 4 | 6 | 9 | 19 |
| RED002 | 2 | 4 | 0 | 1 | 5 | 6 |
| LOD002 | 1 | 2 | 1 | 1 | 1 | 3 |
| LOD001 | 2 | 0 | 0 | 1 | 1 | 2 |
| RED001 | 0 | 1 | 0 | 0 | 1 | 1 |
| REF001 | 0 | 1 | 0 | 0 | 1 | 1 |
| none | 1 | 1 | 0 | 0 | 2 | 2 |
| **All marks** | **16** | **18** | **5** | **9** | **20** | **34** |

MEM001, MIS001, QUD001, QUD002 and QUD003 each had zero marks in all groups.
In particular, the Airlint review checklists contain many question marks, but each bullet
is a separate test the reviewer can apply to a PR. Telling the author to answer those
questions in the guide would defeat the checklist.

## Five recurring patterns

1. **A term is named where the reader needs to use it (19).** At line 45 of the TLS
   tutorial the reader can check dates and names, then reaches «ведёт ли цепочка подписей
   к доверенному центру сертификации». Explain how to recognize that chain for this
   check. A general introduction to cryptography would delay the diagnosis.
2. **A document tour leaves the reader's task (6).** Both English Airlint guides from
   Terra and Luna point the rule reviewer to marketing material. The short note on
   shared source offsets earns its space because a pronunciation edit can move a warning
   on the page. Removing every aside would lose that check.
3. **The conclusion needs one intermediate step (3).** At line 74 of the index tutorial
   the reader learns that an index on two columns helps less with the second one alone.
   Show that rows with the same status can be spread across many users. Repeating that
   column order matters gives the reader nothing to reason from.
4. **A list introduces several mechanisms in one step (2).** Line 26 of the English
   brainlint guide groups decay, aggregation and post-passes as planned work. A reviewer
   needs to know which changes the reader's state and which can withdraw a diagnostic.
   Keep the distinction between current and planned behavior while illustrating one path.
5. **Advice acknowledges a decision without giving the discriminating condition (2).**
   Both passages below use familiar words yet leave the practical question intact.
   Each needs an example showing how two plausible choices have different outcomes.

The isolated RED001 and REF001 marks come from generated introductions. One promises a
Russian Airlint overview directly before giving it. The other points to «указанный commit»
and a request that the standalone brainlint guide never identifies.

## Unmatched reader questions

| Source | Reader's question | Why retain as `none` |
|---|---|---|
| [Index tutorial, line 76](../../corpus/ai-docs/tutorial-db-index-en-luna.md#L76) | Both columns are used by my query. Which one should I put first? | “Put the columns your queries use first” leaves either order eligible. The terms already have meanings. |
| [TLS tutorial, line 79](../../corpus/ai-docs/tutorial-tls-handshake-ru-luna.md#L79) | Can the provider see the domain in this example, and which setting changes that? | The caveat gives no concrete condition for the example's ClientHello. The text never explicitly opens this question. |

These are candidates for a future study of underspecified guidance. Two examples give
little basis for a new rule.

## Offline verification

Run `uv run --frozen python tests/golden/check_cases.py` for the format and `uv run --frozen pytest -q`
for the existing suite. The ten original Markdown/YAML pairs numbered 11–15 exercise
five rules with three reader profiles each. The known-card, preview-aside and successive-question
controls protect edits that would make the articles worse. The goldens specify expected
behavior. The corpus marks are reader judgments collected before detector evaluation.

To check corpus coverage, every quoted span and the table totals, run from the repo root:

```sh
uv run --frozen python - <<'PY'
from collections import Counter, defaultdict
from pathlib import Path
import yaml

root = Path("corpus/ai-docs")
docs = yaml.safe_load((root / "manifest.yaml").read_text())["documents"]
files = list((root / "annotations").glob("*.yaml"))
assert {p.stem for p in files} == {Path(d["file"]).stem for d in docs}
counts = defaultdict(Counter)
for doc in docs:
    source = root / doc["file"]
    annotation = yaml.safe_load((root / "annotations" / source.with_suffix(".yaml").name).read_text())
    assert annotation["document"] == source.name and annotation["persona"] == source.stem
    lines = source.read_text().splitlines()
    for mark in annotation["marks"]:
        assert mark["quote"] in lines[mark["line"] - 1]
        for group in (doc["language"], doc["model"], "all"):
            counts[group][mark["rule"]] += 1
for group, rules in sorted(counts.items()):
    print(group, rules.total(), dict(rules))
PY
```
