"""Instrument ordinary replay without changing its observations or verdicts (issue #308)."""

import hashlib
import io
import json
import subprocess
import tarfile
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint import cli, pipeline
from brainlint.backends import ReplayExtractor
from brainlint.sources import read_source

HERE = Path(__file__).resolve().parent


def digest(obj):
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def audit(source, fixture, config, language):
    supplied, guard, context_blocks = [], [], []
    extract = ReplayExtractor.extract
    check = pipeline._grounded_answer

    def observe(self, sentence, context):
        row = extract(self, sentence, context)
        supplied.append((sentence.id, row.model_dump(mode="json", exclude_defaults=True)))
        context_blocks.append((sentence.id, list(context.code)))
        return row

    def trace(question, observation):
        accepted = check(question, observation)
        guard.append(
            (question.model_dump(mode="json"), observation.model_dump(mode="json"), accepted)
        )
        return accepted

    args = [
        "check",
        str(source),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--lang",
        language,
        "--format",
        "json",
    ]
    if config:
        args += ["--config", str(config)]
    output = io.StringIO()
    with (
        patch.object(ReplayExtractor, "extract", observe),
        patch.object(pipeline, "_grounded_answer", trace),
        redirect_stdout(output),
    ):
        code = cli.main(args)
    if code not in (0, 1):
        raise RuntimeError(output.getvalue())
    report = json.loads(output.getvalue())
    diagnostics = report["diagnostics"]
    qud = [d for d in diagnostics if d["rule_id"] in ("QUD002", "QUD003")]

    def edits(items):
        return [[d["rule_id"], d["line"], d["message"]] for d in items]

    def unlocate(obj):
        if isinstance(obj, dict):
            return {
                k: unlocate(v) for k, v in obj.items() if k not in ("span", "bibliography_span")
            }
        if isinstance(obj, (list, tuple)):
            return [unlocate(x) for x in obj]
        return obj

    document = read_source(str(source))
    return {
        "markdown": hashlib.sha256(source.read_bytes()).hexdigest(),
        "fences": [
            hashlib.sha256(document.text[a:b].encode()).hexdigest() for a, b in document.code_blocks
        ],
        "as_seen_by_extractor": digest(context_blocks),
        "returned_extractions": digest(supplied),
        "guard_full": digest(guard),
        "guard_without_offsets": digest(unlocate(guard)),
        "candidate_questions": [[q["id"], ok] for q, _, ok in guard],
        "opens": [
            [s, q["id"], q["text"]] for s, obs in supplied for q in obs.get("questions_opened", [])
        ],
        "first_edit": edits(diagnostics[:1]),
        "first_qud": edits(qud[:1]),
        "all_qud": edits(qud),
        "final_questions": {
            r["reader"]: [[q["line"], q["text"]] for q in r["open_questions"]]
            for r in report["texts"][0]["summary"]["reader_outcomes"]
        },
    }


def main():
    rows = {}
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        with tarfile.open("qa/reports/d9-evaluation/runtime.tar.gz") as archive:
            archive.extractall(tmp, filter="data")
        for meta in json.loads((tmp / "manifest.json").read_text()):
            doc = meta["id"]
            rows["d9/" + doc] = audit(
                Path("corpus/ai-docs", doc + ".md"),
                tmp / "records" / (doc + ".json"),
                tmp / "configs" / (doc + ".yaml"),
                meta["language"],
            )
        for case, entry in json.loads((HERE / "public-patch.json").read_text()).items():
            original = Path(entry["original"])
            lines = original.read_text().splitlines(keepends=True)
            start, end = entry["replace_lines"]
            lines[start - 1 : end] = [s + "\n" for s in entry["replacement"]]
            variant = tmp / f"{case}.md"
            variant.write_text("".join(lines))
            lang = "ru" if "-ru-" in original.stem else "en"
            rows["qa/" + case] = audit(
                variant,
                tmp / "records" / (original.stem + ".json"),
                tmp / "configs" / (original.stem + ".yaml"),
                lang,
            )
        readme = subprocess.check_output(["git", "show", "bec9a56:README.md"], text=True)
        for case, command in {
            "original": None,
            "equivalent": (
                "uv run brainlint check --fixtures=review.json --backend=replay article.md"
            ),
            "swapped": "uv run brainlint check review.json --backend replay --fixtures article.md",
            "other": "uv run brainlint init",
            "absent": "",
        }.items():
            lines = readme.splitlines()
            if command is not None:
                lines[59] = command
            src = tmp / "README.md"
            src.write_text("\n".join(lines) + "\n")
            rows["readme/" + case] = audit(
                src, HERE.parent / "question-ownership/readme-record.json", None, "en"
            )
    print(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
