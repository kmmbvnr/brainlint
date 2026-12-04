"""Replay both complete arms and deletion checks with paid access disabled."""

import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from advice import advice

DATA = Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def summarize(trace, inputs):
    result = {}
    for key, arms in trace.items():
        result[key] = {}
        for arm, steps in arms.items():
            normalized = [{k: v for k, v in row.items() if k != "seconds"} for row in steps]
            result[key][arm] = dict(
                trace_sha256=digest(normalized), advice=advice(steps, inputs[key]["lang"])
            )
    return result


def main():
    repository = DATA.parents[2]
    env = os.environ | {"PYTHONPATH": str(repository), "BRAINLINT_OFFLINE": "1"}
    env.pop("OPENAI_API_KEY", None)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        with gzip.open(DATA / "responses.json.gz", "rb") as src:
            (root / "responses.json").write_bytes(src.read())
        for script, args in [
            ("run.py", [str(DATA / "inputs.json"), folder]),
            ("ablate.py", [folder]),
        ]:
            subprocess.run(
                [sys.executable, str(DATA / script), *args],
                check=True,
                env=env,
                stdout=subprocess.DEVNULL,
            )
        inputs = json.loads((DATA / "inputs.json").read_text())
        actual = summarize(json.loads((root / "trace.json").read_text()), inputs)
        expected = json.loads((DATA / "outcomes.json").read_text())
        assert expected == actual

        def deletions(p):
            return {
                k: {f: v for f, v in r.items() if f != "seconds"}
                for k, r in json.loads(p.read_text()).items()
            }

        assert deletions(root / "ablation.json") == deletions(DATA / "ablation.json")
        print(f"Verified {len(actual) * 2} state traces, rendered edits and both deletion checks.")


if __name__ == "__main__":
    main()
