"""Replay local frozen inputs, uniformly descriptive fixtures and coded clause controls."""

import argparse
import json
import tempfile
from pathlib import Path

from controls import baseline, compare

from brainlint.sources import read_source
from brainlint.splitter import split_source


def replay(panel, coding):
    sources = json.loads((panel / "manifest.json").read_bytes())
    codes = json.loads(coding.read_bytes())
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        record = Path(folder) / "record.json"
        config = Path(folder) / "config.yaml"
        for key, item in sources.items():
            path = panel / item["source"]
            source = read_source(str(path))
            _, sentences = split_source(source)
            rows = []
            for sent in sentences:
                detail = {"role": "claim", "claims": [sent.text]}
                if sent.text.endswith("?"):
                    detail = {
                        "role": "open_question",
                        "questions_opened": [{"id": sent.id + ".q1", "text": sent.text}],
                    }
                rows.append({"text": sent.text, "extraction": detail})
            record.write_text(json.dumps({"extractions": rows}))
            reader = {
                "id": "target",
                "audience": "primary",
                "stereotype": item["reader_prior"],
                "goal": item["goal"],
                "load_ceiling": 5,
                "informativeness_floor": 0,
            }
            config.write_text(json.dumps({"lang": item["lang"], "personas": [reader]}))
            native = baseline(path, record, config)
            results[key] = {
                "ordinary": {"findings": native},
                "linear": compare(source.text, codes[key], False),
                "preview": compare(source.text, codes[key], True),
            }
            for arm in ("linear", "preview"):
                full = results[key][arm]
                for row in full["trace"]:
                    start, end = row["clause"]
                    retained = [entry for entry in codes[key] if entry["span"][1] <= end]
                    partial = compare(source.text[:end], retained, arm == "preview")
                    assert partial["trace"][-1] == row
                    assert partial["findings"] == [f for f in full["findings"] if f["end"] <= end]
                    for evidence in row["available"].values():
                        span = evidence.get("prose") or evidence.get("structure")
                        assert span is None or span[1] <= start
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("panel", type=Path)
    p.add_argument("coding", type=Path)
    args = p.parse_args()
    print(json.dumps(replay(args.panel, args.coding), ensure_ascii=False, indent=2))
