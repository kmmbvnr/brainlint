"""Run the locked public #308 comparison once, one ephemeral ChatGPT CLI context per prefix."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
HASHES = {
    "dev.json": "937be2351d43e95d5c033e8702660ec5aef8508fc9bee1aca533dd4eb3385146",
    "transfer.json": "e11cdac484c1547048c3eb7a8dba7720916ce587dbdde740c9acc964d81bdc8a",
}


def main(directory):
    items = []
    for file, expected in HASHES.items():
        raw = (directory / file).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected
        group = json.loads(raw)
        items.extend(
            group if isinstance(group, list) else [dict(id=k, **v) for k, v in group.items()]
        )
    assert len(items) == len({r["id"] for r in items}) == 42
    dest = directory / "sessions"
    dest.mkdir()
    prompt = (HERE / "prompt.txt").read_text()
    with tempfile.TemporaryDirectory() as neutral:

        def review(row):
            name = row["id"]
            cmd = [
                "codex",
                "exec",
                "--ephemeral",
                "--skip-git-repo-check",
                "--ignore-user-config",
                "--sandbox",
                "read-only",
                "-m",
                "gpt-6.2-sol",
                "-c",
                'model_reasoning_effort="low"',
                "-o",
                str(dest / (name + ".txt")),
                "-",
            ]
            env = {
                k: v
                for k, v in os.environ.items()
                if k not in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL")
            }
            with (dest / (name + ".log")).open("w") as log:
                res = subprocess.run(
                    cmd,
                    input=prompt + "\n" + json.dumps(row, ensure_ascii=False),
                    text=True,
                    cwd=neutral,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=180,
                )
            return name, res.returncode

        with ThreadPoolExecutor(max_workers=3) as pool:
            for name, status in pool.map(review, items):
                print(name, status, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
