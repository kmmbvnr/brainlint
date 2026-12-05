"""Create a clean participant packet and a separate, frozen scorer packet."""

import argparse
import hashlib
import io
import json
import shutil
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUNDLE_SHA = "9ce71f9ffe2b8522c3da3dd87bc64cce7f87872c7425076f2d17104790077bde"
ARTICLES = {
    "A": "tutorial-db-index-en-luna",
    "B": "tutorial-event-loop-en-terra",
    "C": "airlint-reviewer-en-astra",
}


def prepare(target):
    data = (ROOT / "qa/reports/d9-evaluation/runtime.tar.gz").read_bytes()
    if hashlib.sha256(data).hexdigest() != BUNDLE_SHA:
        raise ValueError("The prediction bundle has changed.")
    sources = ROOT / "corpus/ai-docs"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        manifest = {d["id"]: d for d in json.load(archive.extractfile("manifest.json"))}
        packet = {}
        for letter, stem in ARTICLES.items():
            source = (sources / f"{stem}.md").read_bytes()
            digest = hashlib.sha256(source).hexdigest()
            if digest != manifest[stem]["sha256"]:
                raise ValueError(f"Source changed for article {letter}")
            output = json.load(archive.extractfile(f"outputs/{stem}.json"))
            packet[letter] = (source, digest, output["diagnostics"])
    target.mkdir(parents=True, exist_ok=False)
    reader = target / "reader"
    reader.mkdir()
    shutil.copyfile(HERE / "participant.md", reader / "participant.md")
    scorer = target / "scorer"
    scorer.mkdir()
    for letter, (source, digest, warnings) in packet.items():
        (reader / f"{letter}.md").write_bytes(source)
        prediction = {"article_sha256": digest, "ordered_warnings": warnings}
        (scorer / f"{letter}.json").write_text(json.dumps(prediction, indent=2) + "\n")
        print(letter, digest, len(warnings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    prepare(parser.parse_args().new_directory)
