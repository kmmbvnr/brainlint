"""Rebuild the prototype in temporary files only. Run from the study revision."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def prepare(root):
    for part in [
        "src",
        "tests",
        "scripts",
        "docs/research/matched-gaps",
        "docs/research/permission-cuts",
        "docs/research/balanced-cuts",
        "docs/research/focused-rules",
        "docs/research/pause-notice",
    ]:
        if (ROOT / part).exists():
            shutil.copytree(
                ROOT / part,
                root / part,
                ignore=shutil.ignore_patterns("raw", "__pycache__", ".pytest_cache"),
            )
    subprocess.run(
        ["git", "apply", "--unidiff-zero", str(HERE / "prototype.patch")], cwd=root, check=True
    )
    return root / HERE.relative_to(ROOT)


def reproduce(root):
    folder = prepare(root)
    env = dict(
        os.environ,
        BRAINLINT_OFFLINE="1",
        PYTHONPATH=os.pathsep.join(map(str, [root / "src", root])),
    )
    env.pop("OPENAI_API_KEY", None)

    def run(*args, expected=None):
        r = subprocess.run(
            [sys.executable, *args],
            env=env,
            cwd=folder,
            check=True,
            stdout=subprocess.PIPE if expected else None,
            text=True,
        )
        if expected:
            assert r.stdout == (folder / expected).read_text(), expected

    run("panel453.py", expected="screen.txt")
    run("archive453.py")
    run("score453.py", "--pack")
    run("trace453.py", expected="losses.json")
    run("report453.py", expected="tables.md")
    run("-m", "pytest", "-q", "../../../tests/test_resolution_notices.py")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        reproduce(Path(d))
