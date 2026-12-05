"""Run the shipped CLI offline and apply its whole-sentence cuts to physical copies."""

import argparse
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from brainlint.cli import main


def run(source, config, fixture, review):
    args = [
        "check",
        str(source),
        "--config",
        str(config),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--format",
        "json",
    ]
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(args + (["--passage-review"] if review else []))
    if code not in (0, 1):
        return {"error": err.getvalue().strip(), "exit": code}
    report = json.loads(out.getvalue())
    return {"diagnostics": report["diagnostics"], "summary": report["texts"][0]["summary"]}


def trial(source, config, fixture, dest, work):
    cfg, fx = work / "reader.yaml", work / "record.json"
    cfg.write_text(yaml.safe_dump(config, allow_unicode=True))
    fx.write_text(json.dumps(fixture, ensure_ascii=False))
    ordinary = run(source, cfg, fx, False)
    review = run(source, cfg, fx, True)
    if "error" in review:
        return {"ordinary": ordinary, "review": review}
    summary = review.pop("summary")
    items = summary.pop("passage_review")
    status = summary.pop("passage_review_status")
    assert review | {"summary": summary} == ordinary
    text = source.read_text()
    dest.mkdir(parents=True, exist_ok=True)
    readers = {}
    for persona in config["personas"]:
        pid = persona["id"]
        advice = [item for item in items if item["reader"] == pid]
        visible = text
        for item in reversed(advice):
            a = item["thought"]
            assert text[a["start"] : a["end"]] == a["text"]
            if item["action"] == "cut":
                visible = visible[: a["start"]] + visible[a["end"] :]
        (dest / f"{pid}.txt").write_text(visible)
        readers[pid] = {"actions": advice, "after_cuts": visible}
    return {"ordinary": ordinary["diagnostics"], "status": status, "readers": readers}


def main_study(inputs, dest, work):
    results = {}
    for name, spec in json.loads((inputs / "manifest.json").read_text()).items():
        source = inputs / spec["source"]
        config = yaml.safe_load((inputs / spec["config"]).read_text())
        votes = json.loads((inputs / spec["vote_only"]).read_text())
        linked = json.loads((inputs / spec["supplied_task_links"]).read_text())
        unvoted = votes | {"signals": []}
        span = votes["signals"][0]["text"]
        assert source.read_text().count(span) == 1
        folder = dest / name
        folder.mkdir(parents=True, exist_ok=True)
        # Stress removal even when the writer receives silence or keep advice.
        deletion = source.read_text().replace(span, "", 1)
        (folder / "forced-deletion.txt").write_text(deletion)
        results[name] = {"forced_deletion": deletion}
        enabled = config | {"rules": {"RED002": {"enabled": True}}}
        for arm, cfg, record in [
            ("default", config, unvoted),
            ("enabled", enabled, unvoted),
            ("vote", config, votes),
            ("link", config, linked),
        ]:
            results[name][arm] = trial(source, cfg, record, folder / arm, work)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    with TemporaryDirectory() as tmp:
        results = main_study(args.inputs, args.output, Path(tmp))
    (args.output / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
