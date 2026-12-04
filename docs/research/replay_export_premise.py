"""Offline prefix controls for #124, with explicitly labeled evidence."""

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import make_source

start = "We started nine generated apps."
login = "Every process reached its login screen."
claim = "Therefore each export produces the requested file."
test = "We ran an export in each app and checked its file against the request."
cid = "new:export_check"


def run(lines, *, false_support=False):
    rows = []
    for i, text in enumerate(lines):
        e = {"role": "claim", "claims": [text]}
        if text == claim:
            e["prerequisites"] = [
                {
                    "concept": cid,
                    "proposition": "Each exported file matched the request.",
                    "stated_in_text": test in lines[:i] or false_support,
                }
            ]
        elif text == test:
            e["introduced"] = [{"concept": cid, "surface": "export", "named": True}]
        rows.append({"text": text, "extraction": e})
    result = lint(
        make_source("export.txt", "\n\n".join(lines), "text"),
        load_config(),
        extractor=ReplayExtractor(ReplayFixture(extractions=rows)),
    )
    return (
        [(x.rule_id, x.line, x.column) for x in result.diagnostics],
        [
            (e["kind"], e["sentence"])
            for e in result.analysis.reader_outcomes[0]["history"]
            if e["kind"] in {"gap", "connection", "repair"}
        ],
    )


if __name__ == "__main__":
    for name, end in [("missing", [claim]), ("intact", [test, claim]), ("late", [claim, test])]:
        print(name, run([start, login, *end]))
    print(
        "explicit later match",
        run([start, login, claim, "Each exported file matched the request."]),
    )
    print("false support", run([start, login, claim], false_support=True))
