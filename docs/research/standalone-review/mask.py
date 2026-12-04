"""Convert the native reviews to common fields and preserve original display order."""

import argparse
import json
import re
import secrets
from pathlib import Path


def normalize(result, arm, lines):
    if result["status"] != "complete":
        return {"status": "unavailable", "findings": []}
    response = result["response"]
    if arm == "astra":
        if response["status"] != "completed":
            return {"status": "unavailable", "findings": []}
        try:
            item = json.loads(response["raw"])
            if item == {"line": 0, "reason": "", "edit": ""}:
                return {"status": "complete", "findings": []}
            if not (1 <= item["line"] <= lines and item["reason"].strip() and item["edit"].strip()):
                raise ValueError("unusable advice")
            return {"status": "complete", "findings": [item]}
        except (TypeError, KeyError, ValueError):
            return {"status": "unavailable", "findings": []}
    findings = []
    for d in response["texts"][0]["diagnostics"]:
        # Remove the persona display prefix; the card already names its profile.
        msg = re.sub(r"^Для читателей [\w-]+ ", "", d["message"])
        reason, sep, edit = msg.rpartition(". ")
        findings.append(
            {"line": d["line"], "reason": reason + "." if sep else msg, "edit": edit if sep else ""}
        )
    return {"status": "complete", "findings": findings}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    cases = json.loads(args.manifest.read_text())
    d = args.directory
    labels = ["A", "B"] * (len(cases) // 2)
    secrets.SystemRandom().shuffle(labels)
    mapping = {}
    cards = {}
    for (key, case), label in zip(cases.items(), labels, strict=True):
        arms = {label: "brainlint", ("A" if label == "B" else "B"): "astra"}
        mapping[key] = arms
        n = len(Path(case["text"]).read_text().splitlines())
        cards[key] = {
            letter: normalize(
                json.loads((d / f"{key}-{arms[letter]}.json").read_text()), arms[letter], n
            )
            for letter in ["A", "B"]
        }
    (d / "mapping.json").write_text(json.dumps(mapping))
    public = d / "qa"
    public.mkdir(exist_ok=True)
    (public / "cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
