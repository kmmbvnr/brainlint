"""Compare reminder text at existing or explicitly supplied reference locations."""

import argparse
import contextlib
import io
import json
import os
import tarfile
import tempfile
from pathlib import Path

import yaml

from brainlint.cli import main


def cue(rows, i, ref, lang):
    if ref is None:
        return ""
    concept = ref["concept"]
    target = rows[i]["text"].casefold()
    for j in reversed(range(i)):
        row = rows[j]
        prior = row["text"].casefold()
        refs = row["extraction"].get("introduced", []) + row["extraction"].get("used", [])
        names = {
            r["surface"]
            for r in refs
            if r["concept"] == concept
            and r.get("named", True)
            and r.get("surface")
            and r["surface"].casefold() in prior
        }
        if not names:
            continue
        if not ref.get("named", True):
            if len(names) != 1 or any(n.casefold() in target for n in names):
                return ""
            value = next(iter(names))
            return (
                f"Name “{value}” here (sentence {j + 1})."
                if lang == "en"
                else f"Назовите здесь «{value}» (предложение {j + 1})."
            )
        if {r["concept"] for r in refs} != {concept}:
            continue
        features = {
            p["given"]
            for p in rows[i]["extraction"].get("prerequisites", [])
            if p["concept"] == concept
            and p.get("target")
            and p["target"].casefold() in target
            and p.get("given")
            and p["given"].casefold() in prior
            and p["given"].casefold() not in target
            and all(p["given"].casefold() != name.casefold() for name in names)
        }
        if len(features) == 1:
            value = next(iter(features))
            return (
                f"Remind the reader of “{value}” (sentence {j + 1})."
                if lang == "en"
                else f"Напомните читателю «{value}» (предложение {j + 1})."
            )
    return ""


def cards(source, record, config, lang, panel):
    rows = json.loads(record.read_bytes())["extractions"]
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status = main(
            [
                "check",
                str(source),
                "--fixtures",
                str(record),
                "--backend",
                "replay",
                "--config",
                str(config),
                "--lang",
                lang,
                "--format",
                "json",
            ]
        )
    if status not in (0, 1):
        raise RuntimeError(str(source))
    findings = json.loads(output.getvalue())["diagnostics"]
    cases = []
    for rank, w in enumerate(findings, 1):
        if w["rule_id"] != "MEM001":
            continue
        i = int(w["metrics"]["sentence"][1:]) - 1
        quotes = {e["quote"] for es in w["metrics"]["evidence"].values() for e in es}
        refs = [r for r in rows[i]["extraction"].get("used", []) if r.get("surface") in quotes]
        assert len(refs) <= 1, (source, i, refs)
        cases.append(
            dict(
                rank=rank,
                sentence=i + 1,
                line=w["line"],
                target=rows[i]["text"],
                shipped=w["message"],
                grounded=cue(rows, i, next(iter(refs), None), lang),
                silence="",
            )
        )
    result = dict(
        total=len(findings), active=cases, first=findings[0]["message"] if findings else ""
    )
    if panel:
        i = len(rows) - 1
        (ref,) = rows[i]["extraction"]["used"]
        label = yaml.safe_load(config.read_bytes())["concepts"][ref["concept"]]
        result["conditional"] = dict(
            target=rows[i]["text"],
            shipped=(f"Name “{label}” here." if lang == "en" else f"Назовите здесь «{label}»."),
            grounded=cue(rows, i, ref, lang),
            silence="",
        )
    return result


def main_study(panel):
    os.environ["BRAINLINT_OFFLINE"] = "1"
    study = {}
    for key, m in json.loads((panel / "manifest.json").read_bytes()).items():
        paths = [panel / m[k] for k in ("source", "record", "config")]
        study[key] = cards(*paths, yaml.safe_load(paths[-1].read_bytes())["lang"], True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open("qa/reports/d9-evaluation/runtime.tar.gz") as tar:
            tar.extractall(root, filter="data")
        for m in json.loads((root / "manifest.json").read_bytes()):
            name = m["id"]
            study[name] = cards(
                Path("corpus/ai-docs") / f"{name}.md",
                root / "records" / f"{name}.json",
                root / "configs" / f"{name}.yaml",
                m["language"],
                False,
            )
    return study


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    print(json.dumps(main_study(parser.parse_args().panel), ensure_ascii=False, indent=2))
