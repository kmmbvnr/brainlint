"""Reproduce native CLI diagnostics and the masked three-arm reports offline."""

import gzip
import hashlib
import json
import os
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from evidence import card

from brainlint.cli import main

ROOT = Path(__file__).resolve().parent


def verify():
    data = json.loads(gzip.decompress((ROOT / "evidence.json.gz").read_bytes()))
    os.environ["BRAINLINT_OFFLINE"] = "1"
    cards = {}
    with tempfile.TemporaryDirectory() as work:
        temp = Path(work)
        for key, reading in data["cases"].items():
            stem = key.rsplit("-", 1)[0]
            source = temp / (stem + ".txt")
            source.write_text(data["sources"][stem])
            config = temp / "reader.yaml"
            config.write_text(reading["config"])
            record = temp / "record.json"
            record.write_text(json.dumps(reading["record"]))
            stream = StringIO()
            with redirect_stdout(stream):
                rc = main(
                    [
                        "check",
                        str(source),
                        "--backend",
                        "replay",
                        "--fixtures",
                        str(record),
                        "--config",
                        str(config),
                        "--format",
                        "json",
                    ]
                )
            assert rc in (0, 1), key
            diagnostics = json.loads(stream.getvalue())["diagnostics"]
            assert [
                {k: d[k] for k in ("line", "column", "rule_id", "message")} for d in diagnostics
            ] == reading["cli"]["diagnostics"], key
            prefix = []
            for row, line in zip(reading["rows"], source.read_text().splitlines(), strict=True):
                payload = {"earlier": prefix, "current": line}
                assert (
                    row["gate_id"]
                    == hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()
                )
                gate = row["gate"]
                assert row["pass"] == (
                    gate["status"] != "complete" or gate["response"]["kind"] != "premise_only"
                )
                prefix.append(line)
            cards[key] = {label: card(reading, arm) for label, arm in data["mapping"][key].items()}
    serialized = json.dumps(cards, ensure_ascii=False, indent=2) + "\n"
    print(f"{len(cards)} ordinary CLI reports and prefix traces verified.")
    print("Masked cards SHA256", hashlib.sha256(serialized.encode()).hexdigest())


if __name__ == "__main__":
    verify()
