"""Replay the shipped CLI and export the RED001 source spans for paired scoring."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


def run(source, config, record, language, floor):
    settings = yaml.safe_load(config.read_text())
    if floor != "original":
        for persona in settings["personas"]:
            persona["informativeness_floor"] = int(floor)
    with tempfile.TemporaryDirectory() as tmp:
        active = Path(tmp) / "readers.yaml"
        active.write_text(yaml.safe_dump(settings, allow_unicode=True))
        cmd = [
            sys.executable,
            "-m",
            "brainlint",
            "check",
            str(source),
            "--lang",
            language,
            "--backend",
            "replay",
            "--fixtures",
            str(record),
            "--config",
            str(active),
            "--format",
            "json",
        ]
        proc = subprocess.run(
            cmd, capture_output=True, env={**os.environ, "BRAINLINT_OFFLINE": "1"}
        )
        if proc.returncode not in (0, 1):
            raise RuntimeError(proc.stderr.decode())
        result = json.loads(proc.stdout)
    assert len(result["texts"]) == 1
    source_text = source.read_text()
    return [
        {
            "kind": d["metrics"].get("variant", "sentence"),
            "lines": [d["line"], d["end_line"]],
            "readers": d["metrics"]["personas"],
            "advice": d["message"],
            "source": source_text[d["start"] : d["end"]],
        }
        for d in result["diagnostics"]
        if d["rule_id"] == "RED001"
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="extracted #261 runtime.tar.gz")
    parser.add_argument("--controls", type=Path, help="QA held-input directory")
    args = parser.parse_args()
    if args.controls:
        root = args.controls
        cases = json.loads((root / "manifest.json").read_text())
        results = {}
        for name, case in cases.items():
            rows = {}
            for config in case["configs"]:
                rows[config] = run(
                    root / case["source"],
                    root / config,
                    root / case["record"],
                    case["lang"],
                    "original",
                )
            results[name] = rows
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return
    bundle = args.bundle
    documents = {}
    for item in json.loads((bundle / "manifest.json").read_text()):
        name = item["id"]
        documents[name] = (
            Path("corpus/ai-docs") / (name + ".md"),
            bundle / "configs" / (name + ".yaml"),
            bundle / "records" / (name + ".json"),
            item["language"],
        )
    for lang, name in [("en", "event-loop"), ("ru", "hash-table")]:
        root = Path("examples") / lang
        documents[name] = (
            root / (name + ".md"),
            root / "brainlint.yaml",
            root / "fixtures" / (name + ".json"),
            lang,
        )
    root = Path("tests/fixtures/spring")
    documents["spring"] = (root / "spring.txt", root / "readers.yaml", root / "record.json", "ru")
    print(
        json.dumps(
            {
                name: {floor: run(*files, floor) for floor in ("original", "0", "1")}
                for name, files in documents.items()
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
