"""Run the pinned TAACO headless function on one predecessor/current pair per file."""

import ast
import csv
import os
import sys
import tempfile
from pathlib import Path

import spacy
import yaml

ROOT = Path(__file__).resolve().parents[3]
RULES = {"REF001", "MEM001", "LOD002"}


def main(taaco, output):
    # Use the reference invocation's option names, enabling only four lexical indices.
    line = next(
        s for s in (taaco / "README.md").read_text().splitlines() if s.startswith("sampleVars =")
    )
    flags = dict.fromkeys(ast.literal_eval(line.split("=", 1)[1].strip()), False)
    flags.update(
        dict.fromkeys(
            (
                "wordsContent",
                "wordsNoun",
                "wordsArgument",
                "wordsAll",
                "overlapSentence",
                "overlapAdjacent",
            ),
            True,
        )
    )
    nlp = spacy.load("en_core_web_sm")
    sys.path.insert(0, str(taaco))
    from TAACOnoGUI import runTAACO

    os.chdir(taaco)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        mapping = {}
        for file in sorted((ROOT / "tests/golden").glob("en-*.yaml")):
            case = yaml.safe_load(file.read_text())
            for prev, cur in zip(case["sentences"], case["sentences"][1:], strict=False):
                filename = f"{file.stem}_s{cur['n']}.txt"
                sentences = [prev["text"], cur["text"]]
                (folder / filename).write_text("\n".join(sentences))
                labels = cur["expect"].values()
                positives = sorted({e["verdict"] for e in labels if e["strict"] == "hard"} & RULES)
                segment_count = sum(len(list(nlp(s).sents)) for s in sentences)
                mapping[filename] = dict(
                    case=file.stem,
                    previous=prev["n"],
                    current=cur["n"],
                    segments=segment_count,
                    positive="+".join(positives),
                    control=int(
                        all(
                            e["strict"] == "hard"
                            and e["verdict"] == "ok"
                            and not e.get("alternatives")
                            for e in labels
                        )
                    ),
                )
        raw = folder / "output.csv"
        runTAACO(str(folder), str(raw), flags)
        with raw.open() as f:
            rows = list(csv.DictReader(f))
        assert {r["Filename"] for r in rows} == mapping.keys()
        fields = [
            k
            for k in rows[0]
            if k.startswith("adjacent_overlap_")
            and not k.startswith("adjacent_overlap_binary_")
            and not k.endswith("_div_seg")
        ]
        with output.open("w") as f:
            writer = csv.DictWriter(
                f, fieldnames=[*next(iter(mapping.values())), *fields], lineterminator="\n"
            )
            writer.writeheader()
            for row in sorted(
                rows,
                key=lambda r: (mapping[r["Filename"]]["case"], mapping[r["Filename"]]["current"]),
            ):
                writer.writerow(mapping[row["Filename"]] | {k: row[k] for k in fields})


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
