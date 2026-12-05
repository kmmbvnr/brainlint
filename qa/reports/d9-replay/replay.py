"""Run from the repository root: python replay.py OUTPUT_DIRECTORY."""

import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

REVISIONS = ("efb0d31", "056edc2", "118acd8", "9d0fff5", "807c7b5", "9562eca", "15e0fb7")
REFERENCE = Path("qa/reports/d9-evaluation")
BUNDLE_SHA = "9ce71f9ffe2b8522c3da3dd87bc64cce7f87872c7425076f2d17104790077bde"


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def signature(warning):
    return (
        warning["start"],
        warning["end"],
        warning["rule_id"],
        tuple(warning["metrics"]["personas"]),
    )


def pair(old, new):
    """Compare one-to-one on source span, rule and readers, exposing all changed fields."""
    before = {signature(w): (i, w) for i, w in enumerate(old, 1)}
    after = {signature(w): (i, w) for i, w in enumerate(new, 1)}
    assert len(before) == len(old) and len(after) == len(new)
    rows = []
    for key in sorted(before.keys() | after.keys()):
        i, a = before.get(key, (None, None))
        j, b = after.get(key, (None, None))
        status = (
            "added" if a is None else "removed" if b is None else "same" if a == b else "changed"
        )
        changes = (
            []
            if a is None or b is None
            else sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        )
        rows.append(
            {
                "before": i,
                "after": j,
                "rule": key[2],
                "line": (a or b)["line"],
                "status": status,
                "fields": changes,
            }
        )
    return rows


def run(meta, *, root, environment, version, result_dir):
    name = meta["id"]
    path = Path("corpus/ai-docs") / f"{name}.md"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"]
    args = [
        sys.executable,
        "-m",
        "brainlint",
        "check",
        str(path),
        "--lang",
        meta["language"],
        "--config",
        str(root / "configs" / f"{name}.yaml"),
        "--backend",
        "replay",
        "--fixtures",
        str(root / "records" / f"{name}.json"),
        "--format",
        "json",
    ]
    r = subprocess.run(args, capture_output=True, env=environment)
    if r.returncode not in (0, 1):
        raise RuntimeError(r.stderr.decode())
    report = json.loads(r.stdout)
    assert len(report["texts"]) == 1
    diagnostics = report["diagnostics"]
    if version == REVISIONS[0]:
        assert diagnostics == read(root / "outputs" / f"{name}.json")["diagnostics"]
    (result_dir / f"{name}.json").write_bytes(r.stdout)
    return name, diagnostics


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    bundle = REFERENCE / "runtime.tar.gz"
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == BUNDLE_SHA
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(bundle) as archive:
            archive.extractall(root, filter="data")
        manifest = read(root / "manifest.json")
        assert len(manifest) == 12
        previous = {}
        stages = {}
        for version in REVISIONS:
            frozen = root / version
            archive_bytes = subprocess.check_output(["git", "archive", version, "src"])
            with tarfile.open(fileobj=io.BytesIO(archive_bytes)) as archive:
                archive.extractall(frozen, filter="data")
            environment = {
                **os.environ,
                "BRAINLINT_OFFLINE": "1",
                "PYTHONPATH": str(frozen / "src"),
            }
            environment.pop("OPENAI_API_KEY", None)
            result_dir = output / version
            result_dir.mkdir(exist_ok=True)

            with ThreadPoolExecutor(max_workers=4) as pool:
                current = dict(
                    pool.map(
                        partial(
                            run,
                            root=root,
                            environment=environment,
                            version=version,
                            result_dir=result_dir,
                        ),
                        manifest,
                    )
                )
            delta = [row for name in current for row in pair(previous.get(name, []), current[name])]
            stages[version] = {
                "n": len(current),
                "warnings": sum(map(len, current.values())),
                "versus_previous": dict(Counter(row["status"] for row in delta)),
            }
            if version == REVISIONS[0]:
                original = current
            previous = current
            print(version, stages[version], flush=True)
        write(output / "stage-summary.json", stages)
        write(output / "rows.json", {doc: pair(original[doc], current[doc]) for doc in current})


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
