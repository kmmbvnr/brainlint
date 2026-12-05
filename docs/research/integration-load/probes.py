"""Engineering probes. These controlled readings have no independent editorial labels."""

import json
import tempfile
from pathlib import Path

import yaml
from replay import replay

MATERIAL = {
    "en": {
        "terms": ["wax", "ink", "mesh", "felt"],
        "observation": "The wax pressed against the mesh leaves two bands.",
        "dependent": "Use that count to choose the ink and felt.",
        "independent": "Use the tray number to choose the ink and felt.",
        "premise": "The band count determines the material choice.",
        "short": "At the next inspection, the wax covers the ink, mesh and felt.",
        "distant": "The wax, at the next inspection, covers the ink, mesh and felt.",
    },
    "ru": {
        "terms": ["воск", "тушь", "сетка", "фетр"],
        "observation": "Там, где соединяются воск и сетка, остаются две полосы.",
        "dependent": "По этому числу выбирают тушь и фетр.",
        "independent": "По номеру лотка выбирают тушь и фетр.",
        "premise": "Число полос определяет выбор материала.",
        "short": "При следующем осмотре воск, тушь, сетка и фетр попадут в опись.",
        "distant": "Воск, тушь, сетка и фетр при следующем осмотре попадут в опись.",
    },
}


def probes():
    outputs = {}
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        source, record, config = (folder / n for n in ("case.txt", "record.json", "config.yaml"))
        for lang, m in MATERIAL.items():
            ids = ["wax", "ink", "mesh", "felt"]
            concepts = dict(zip(ids, m["terms"], strict=True))
            for prior in (0, 1, 2):
                persona = dict(
                    id="target",
                    stereotype="Print technician",
                    goal="Choose materials.",
                    load_ceiling=3,
                    informativeness_floor=0,
                    overlay=dict.fromkeys(ids, prior),
                )
                config.write_text(
                    yaml.safe_dump(dict(personas=[persona], concepts=concepts), allow_unicode=True)
                )
                conditions = (
                    "independent",
                    "implicit",
                    "explicit",
                    "short",
                    "distant",
                    "introduced",
                )
                for kind in conditions:
                    if kind == "introduced":
                        texts = [m["short"]]
                    elif kind in ("short", "distant"):
                        texts = [m[kind]]
                    else:
                        texts = [
                            m["observation"],
                            m["independent" if kind == "independent" else "dependent"],
                        ]
                    rows = []
                    for pos, t in enumerate(texts):
                        refs = [
                            dict(concept=k, surface=v)
                            for k, v in concepts.items()
                            if v in t.casefold()
                        ]
                        ext = dict(
                            role="claim" if pos == 0 else "instruction", used=refs, claims=[t]
                        )
                        if kind == "introduced":
                            ext["introduced"] = ext.pop("used")
                        if pos == 1 and kind == "explicit":
                            ext["prerequisites"] = [
                                dict(
                                    concept="mesh",
                                    given=texts[0],
                                    target=t,
                                    proposition=m["premise"],
                                    stated_in_text=True,
                                )
                            ]
                        rows.append(dict(text=t, extraction=ext))
                    source.write_text("\n\n".join(texts))
                    record.write_text(json.dumps(dict(extractions=rows)))
                    outputs[f"{lang}-{kind}-{prior}"] = replay(source, record, config, lang)
    return outputs


if __name__ == "__main__":
    print(json.dumps(probes(), ensure_ascii=False, sort_keys=True))
