"""Single-reference ablation on a registered alias shared by two meanings."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from contract import controls

from brainlint.canonical import Canonicalizer, snake_id


def examples():
    cases = {}
    for lang, known, label, alias, local, novel, original in [
        (
            "en",
            "musical_scale",
            "sequence of musical pitches",
            "scale",
            "weighing_scale",
            "Calibrate the scale before weighing the parcel.",
            "Play the scale before the song.",
        ),
        (
            "ru",
            "sheet",
            "лист бумаги",
            "лист",
            "leaf",
            "Под лупой рассмотрите лист дерева.",
            "Вложите лист в конверт.",
        ),
    ]:
        for name, text, raw in [
            ("distinct", novel, "new:" + local),
            ("alias", original, "new:local_item"),
            ("exact", original, known),
        ]:
            cases[lang + "-" + name] = dict(
                lang=lang,
                text=text,
                concepts={known: {"label": label, "aliases": [alias]}},
                overlay={known: 3},
                observation={"role": "instruction", "used": [{"concept": raw, "surface": alias}]},
            )
    return cases


def compare(folder):
    cases = examples()
    real = Canonicalizer.resolve

    def explicit_local(self, concept, surface="", named=True):
        if concept.startswith("new:") and snake_id(concept[4:]) not in self.vocabulary:
            # Single-reference probe: preserve the supplied local ID on this arm.
            return concept
        return real(self, concept, surface, named)

    arms = {}
    for label in ["shipped", "explicit-local"]:
        with patch.object(Canonicalizer, "resolve", real if label == "shipped" else explicit_local):
            root = folder / label
            root.mkdir()
            arms[label] = {}
            for name, case in cases.items():
                isolated = root / name
                isolated.mkdir()
                arms[label].update(controls({name: case}, isolated))
    return arms


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        result = compare(Path(tmp))
    Path(sys.argv[1]).write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
