"""Replay each ordinary CLI output and report recorded study usage without a network call."""

import argparse
import gzip
import json
import os
import tempfile
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from brainlint.cli import main


def verify(archive):
    data = json.loads(gzip.decompress(archive.read_bytes()))
    os.environ["BRAINLINT_OFFLINE"] = "1"
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        for key, reading in data["readings"].items():
            stem = key.split("-")[0]
            source = folder / f"{stem}.txt"
            config = folder / f"{key}.yaml"
            fixture = folder / f"{key}.json"
            source.write_text(data["sources"][stem])
            config.write_text(reading["config"])
            fixture.write_text(json.dumps(reading["record"]))
            output = StringIO()
            with redirect_stdout(output):
                rc = main(
                    [
                        "check",
                        str(source),
                        "--config",
                        str(config),
                        "--backend",
                        "replay",
                        "--fixtures",
                        str(fixture),
                        "--format",
                        "json",
                    ]
                )
            if rc not in (0, 1):
                raise ValueError(key)
            rendered = json.loads(output.getvalue())["diagnostics"]
            actual = [{k: d[k] for k in ("rule_id", "message", "line", "column")} for d in rendered]
            if actual != reading["cli"]["diagnostics"]:
                raise ValueError(f"{key}: changed diagnostics")
    print(f"Replayed {len(data['readings'])} ordinary CLI reports.")
    for arm in ("cli", "warrant", "triplets"):
        rows = [r for r in data["calls"] if r["label"].split("/")[0] == arm]
        print(arm, len(rows), f"USD {sum(row['usd'] for row in rows):.8f}")
        if arm != "cli":
            print(
                dict(
                    Counter(o["status"] for r in data["readings"].values() for o in r[arm].values())
                )
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    verify(p.parse_args().archive)
