"""Try the same full passages through the installed CLI and existing extraction cache."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

inputs = json.loads(Path(sys.argv[1]).read_text())
env = os.environ.copy()
env.pop("OPENAI_API_KEY", None)
env["BRAINLINT_OFFLINE"] = "1"
results = {}
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name, row in inputs.items():
        text = root / "guide.txt"
        text.write_text("\n\n".join(row["passage"]))
        config = root / "reader.yaml"
        config.write_text(
            yaml.safe_dump(
                {
                    "lang": row["lang"],
                    "personas": [
                        {
                            "id": "reader",
                            "stereotype": row["prior"],
                            "audience": "primary",
                            "load_ceiling": 3,
                            "informativeness_floor": 0,
                        }
                    ],
                },
                allow_unicode=True,
            )
        )
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "brainlint",
                "check",
                str(text),
                "--config",
                str(config),
                "--backend",
                "openai",
                "--format",
                "json",
            ],
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        output = json.loads(proc.stdout.replace(str(root), "<work>"))
        results[name] = {
            "exit": proc.returncode,
            "output": output,
            "stderr": proc.stderr.replace(str(root), "<work>"),
        }
Path(sys.argv[2]).write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
