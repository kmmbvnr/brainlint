"""Prepare independent main-arm cards and separately labeled extraction-only cards."""

import argparse
import json
import random
import re
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def position_cards(folder, key, arm, lines):
    edits = []
    unavailable = []
    for line in lines:
        item = read(folder / f"{key}-{arm}-{line}.json")
        if item["status"] == "no_triplet":
            continue
        if item["status"] != "complete":
            unavailable.append(line)
            continue
        d = item["response"]
        if d["action"] != "none":
            edits.append({"line": line, "advice": d["reason"] + " " + d["edit"]})
    return {"edits": edits, "unavailable": unavailable}


def main(folder):
    manifest = read(folder / "manifest.json")
    cards = {}
    mapping = {}
    controls = {}
    first = ["cli", "warrant"] * (len(manifest) // 2)
    random.SystemRandom().shuffle(first)
    for (key, pair), arm in zip(manifest.items(), first, strict=True):
        lines = [
            i for i, s in enumerate(Path(pair["text"]).read_text().splitlines(), 1) if s.strip()
        ]
        cli = read(folder / f"{key}-cli.json")
        native = {"edits": [], "unavailable": []}
        if cli["status"] != "complete":
            native["unavailable"] = lines
        else:
            for d in cli["response"]["diagnostics"]:
                msg = re.sub(r"^(?:For readers?|Для читателей) [\w-]+ ", "", d["message"])
                native["edits"].append({"line": d["line"], "advice": msg})
        values = {"cli": native, "warrant": position_cards(folder, key, "warrant", lines)}
        mapping[key] = {"A": arm, "B": "cli" if arm == "warrant" else "warrant"}
        cards[key] = {label: values[name] for label, name in mapping[key].items()}
        controls[key] = position_cards(folder, key, "triplets", lines)
    blind = folder / "qa"
    blind.mkdir(exist_ok=True)
    write(folder / "mapping.json", mapping)
    write(blind / "cards.json", cards)
    write(blind / "control.json", controls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
