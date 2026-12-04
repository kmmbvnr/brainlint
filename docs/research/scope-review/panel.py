"""Prepare three-arm execution or mask all unique reviews after candidate freeze."""

import argparse
import importlib.util
import json
import random
from pathlib import Path

MASK_PATH = Path(__file__).resolve().parents[1] / "standalone-review" / "mask.py"
spec = importlib.util.spec_from_file_location("review_mask", MASK_PATH)
mask = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mask)


def prepare(source, out):
    cases = [p.stem for p in source.glob("*.yaml")]
    if len(cases) != 8:
        raise ValueError("expected two profiles for each of four sources")
    rng = random.SystemRandom()
    rng.shuffle(cases)
    order = ["brainlint", "astra"] * 4
    rng.shuffle(order)
    baseline = {}
    candidate = {}
    for k, first in zip(cases, order, strict=True):
        text = source / (k.rsplit("-", 1)[0] + ".txt")
        config = source / (k + ".yaml")
        assert text.exists() and config.exists()
        files = dict(text=str(text), config=str(config))
        baseline[k] = files | {"order": [first, "astra" if first == "brainlint" else "brainlint"]}
        candidate["candidate-" + k] = files | {"order": ["brainlint"]}
    for arm, manifest in [("baseline", baseline), ("candidate", candidate)]:
        (out / f"{arm}-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def blind(out):
    cases = json.loads((out / "baseline-manifest.json").read_text())
    cards = {}
    mapping = {}
    for k, c in cases.items():
        n = len(Path(c["text"]).read_text().splitlines())
        arms = ["baseline", "candidate", "astra"]
        random.SystemRandom().shuffle(arms)
        cards[k] = {}
        mapping[k] = {}
        seen = {}
        for arm in arms:
            stem = {
                "baseline": f"{k}-brainlint",
                "candidate": f"candidate-{k}-brainlint",
                "astra": f"{k}-astra",
            }[arm]
            native = json.loads((out / (stem + ".json")).read_text())
            advice = mask.normalize(native, "astra" if arm == "astra" else "brainlint", n)
            sig = json.dumps(advice, sort_keys=True)
            if sig not in seen:
                label = chr(ord("A") + len(seen))
                seen[sig] = label
                cards[k][label] = advice
            mapping[k][arm] = seen[sig]
    (out / "arm-key.json").write_text(json.dumps(mapping, indent=2) + "\n")
    folder = out / "qa"
    folder.mkdir(exist_ok=True)
    (folder / "cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--prepare-from", type=Path)
    args = parser.parse_args()
    if args.prepare_from:
        prepare(args.prepare_from.resolve(), args.directory)
    else:
        blind(args.directory)
