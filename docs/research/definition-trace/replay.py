"""Offline evidence for fixed D9 annotations. Run from repository root."""

import csv
import hashlib
import io
import json
import sys
import tarfile
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from brainlint.cli import main
from brainlint.rules.decider import RuleDecider

HERE = Path(__file__).resolve().parent
CORPUS = Path("corpus/ai-docs")
BUNDLE = Path("qa/reports/d9-evaluation/runtime.tar.gz")


def check(args):
    output = io.StringIO()
    with redirect_stdout(output):
        code = main(args)
    if code not in (0, 1):
        raise RuntimeError(code)
    return json.loads(output.getvalue())["diagnostics"]


def run(doc, marks, root):
    source = CORPUS / f"{doc}.md"
    text = source.read_text()
    record = root / "records" / f"{doc}.json"
    config = root / "configs" / f"{doc}.yaml"
    args = [
        "check",
        str(source),
        "--backend",
        "replay",
        "--lang",
        doc.split("-")[-2],
        "--config",
        str(config),
        "--format",
        "json",
        "--fixtures",
        str(record),
    ]
    ordinary = check(args)
    fixture = json.loads(record.read_text())
    lines = text.splitlines(keepends=True)
    decide = RuleDecider.decide
    audit = []
    for mark in marks:
        line = int(mark["line"])
        phrase = mark["target"]
        offset = sum(map(len, lines[: line - 1])) + lines[line - 1].index(phrase)
        info = {"line": line, "target": phrase, "offset": offset}
        audit.append(info)

        def observe(self, sentence, extraction, persona, state, *, offset=offset, info=info):
            decision = decide(self, sentence, extraction, persona, state)
            if sentence.span[0] <= offset < sentence.span[1]:
                index = int(sentence.id[1:]) - 1
                row = fixture["extractions"][index]
                assert row["text"] == sentence.text
                refs = []
                for field in ("introduced", "used"):
                    for ref in getattr(extraction, field):
                        prev = state.concepts.get(ref.concept)
                        refs.append(
                            {
                                "field": field,
                                **ref.model_dump(),
                                "prior": int(state.level(ref.concept)),
                                "taught": bool(prev and prev.taught),
                                "last": prev.last_seen if prev else None,
                                "term": self.terms.quote(ref, sentence.text),
                            }
                        )
                info.update(
                    index=index,
                    sentence=sentence.text,
                    bounds=sentence.span,
                    refs=refs,
                    raw={f: row["raw"][f] for f in ("introduced", "used")},
                    candidates=[s.model_dump() for s in decision.candidates],
                )
            return decision

        with patch.object(RuleDecider, "decide", observe):
            assert check(args) == ordinary
        assert "index" in info
        sid = "s" + str(info["index"] + 1)
        info["actual"] = [w for w in ordinary if w["metrics"].get("sentence") == sid]
        # Supply only one corrected reference in the recorded observation at this prefix.
        # Reuse its ID when a reference already expresses the exact target. Keep all
        # other concepts, reader priors, config, ranking and later observations fixed.
        edited = json.loads(record.read_text())
        obs = edited["extractions"][info["index"]]["extraction"]
        exact = [
            r
            for r in info["refs"]
            if r["surface"].strip("«»`").casefold() == phrase.strip("«»`").casefold()
        ]
        cid = exact[0]["concept"] if exact else "new:research_target"
        for field in ("introduced", "used"):
            obs[field] = [r for r in obs.get(field, []) if r["concept"] != cid]
        obs["used"].append({"concept": cid, "surface": phrase, "named": True})
        changed = root / "intervention.json"
        changed.write_text(json.dumps(edited))
        result = check([*args[:-1], str(changed)])
        info["oracle"] = [w for w in result if w["metrics"].get("sentence") == sid]
    return {
        "count": len(ordinary),
        "marks": audit,
        "displayed_definitions": [d for d in ordinary if d["rule_id"] == "LOD003"],
    }


if __name__ == "__main__":
    targets = list(csv.DictReader((HERE / "targets.csv").open()))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with tarfile.open(BUNDLE) as archive:
            archive.extractall(folder, filter="data")
        manifest = json.loads((folder / "manifest.json").read_text())
        assert len(manifest) == 12
        for doc in manifest:
            digest = hashlib.sha256((CORPUS / (doc["id"] + ".md")).read_bytes()).hexdigest()
            assert digest == doc["sha256"]
        with Path("qa/reports/d9-replay/marks.csv").open() as marks_file:
            gold = {
                (r["document"], r["line"])
                for r in csv.DictReader(marks_file)
                if r["rule"] == "LOD003"
            }
        assert len(targets) == len(gold) == 19
        assert {(r["document"], r["line"]) for r in targets} == gold
        results = {
            p.stem: run(p.stem, [m for m in targets if m["document"] == p.stem], folder)
            for p in sorted(CORPUS.glob("*.md"))
        }
    Path(sys.argv[1]).write_text(json.dumps(results, ensure_ascii=False, indent=2))
