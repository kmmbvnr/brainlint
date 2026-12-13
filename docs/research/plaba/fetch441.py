"""Explicit download step. Never imported by tests or inference."""

import subprocess

from predict441 import HERE, verify

REF = "153082e7d58b833d5e2f481b92fdcf9248c60d11"

if __name__ == "__main__":
    (HERE / "raw").mkdir(exist_ok=True)
    for name in ("sentences", "annotations", "document_ratings", "mcq_items", "mcq_responses"):
        raw = subprocess.check_output(
            [
                "gh",
                "api",
                "-H",
                "Accept: application/vnd.github.raw",
                f"repos/SDS-NLP/PLABA-EVAL/contents/dataset/{name}.csv?ref={REF}",
            ]
        )
        (HERE / "raw" / f"{name}.csv").write_bytes(raw)
    verify("data.sha256")
