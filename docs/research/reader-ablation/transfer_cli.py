"""Run the ordinary CLI on frozen fresh configs using the shared #265 meter."""

import argparse
import json
import os
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from meter import Meter

from brainlint.cli import main


class Client:
    def __init__(self, meter):
        self.responses = self
        self.meter = meter

    def create(self, **params):
        params.update(max_output_tokens=1400, service_tier="default")
        return self.meter.call("extraction", params)


def run(source, out):
    stage = out / "transfer-a"
    stage.mkdir(exist_ok=True)
    meter = Meter(out, "transfer")
    client = Client(meter)
    os.environ["BRAINLINT_CACHE"] = str(out / "extraction-cache")
    for key, files in json.loads((source / "readings.json").read_text()).items():
        dest = stage / f"{key}.json"
        if dest.exists():
            continue
        stream = StringIO()
        with patch("openai.OpenAI", return_value=client), redirect_stdout(stream):
            rc = main(
                [
                    "check",
                    str(source / files["source"]),
                    "--config",
                    str(source / files["config"]),
                    "--backend",
                    "openai",
                    "--record",
                    str(stage / f"{key}-record.json"),
                    "--format",
                    "json",
                ]
            )
        if rc not in (0, 1):
            raise ValueError(f"{key}: CLI exit {rc}")
        dest.write_text(stream.getvalue())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    run(a.source, a.out)
