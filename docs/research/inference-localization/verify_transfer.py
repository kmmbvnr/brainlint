"""Recreate all twenty transfer outputs from the public bundle, without credentials."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import run

DATA = Path(__file__).parent


def main():
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ["BRAINLINT_OFFLINE"] = "1"
    cases = json.loads((DATA / "transfer.json").read_text())
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for key, case in cases.items():
            src, cfg, fixture = [root / (key + ext) for ext in (".txt", ".yaml", ".json")]
            src.write_text(case["text"])
            cfg.write_text(case["config_yaml"])
            fixture.write_text(case["fixture_json"])
            for arm in ("baseline", "candidate"):
                result = run(key, src, cfg, fixture, arm, {key: case["observations"]})
                actual = [[d["line"], d["rule_id"], d["message"]] for d in result["diagnostics"]]
                assert actual == case["expected"][arm], (key, arm, actual)
    print(f"{len(cases) * 2} ordinary transfer reports reproduced")


if __name__ == "__main__":
    main()
