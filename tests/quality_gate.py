"""Run the hard golden windows and D9 CLI replay from the repository root."""

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import yaml

from tests.d9_report import Coverage
from tests.golden_runner import PRIORITY, ROOT, evaluate
from tests.golden_runner import score as score_golden

D9 = Path("qa/reports/d9-replay")
sys.path.insert(0, str(D9.resolve()))
sys.path.insert(0, str((D9.parent / "d9-evaluation").resolve()))
from replay import BUNDLE_SHA, REFERENCE, run  # noqa: E402
from score import CORPUS, measure  # noqa: E402

BASELINE = Path("qa/baseline/quality.json")
LUNA_GATE_DIR = ROOT / "fixtures/luna_gate"
LUNA_GOLDENS_ARCHIVE = LUNA_GATE_DIR / "goldens.tar.gz"
LUNA_D9_ARCHIVE = LUNA_GATE_DIR / "d9.tar.gz"


def luna_gate():
    """Replay recorded decider: luna regression cases offline (EN + RU, positive + silence)."""
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.sources import make_source

    cases = json.loads((LUNA_GATE_DIR / "cases.json").read_text(encoding="utf-8"))
    failures = []
    for case in cases:
        cfg = load_config(
            overrides={
                "lang": case["lang"],
                "decider": "luna",
                "concepts": case["concepts"],
                "personas": case["personas"],
                "llm": {
                    "backend": "replay",
                    "fixtures": str(LUNA_GATE_DIR / case["fixture"]),
                },
            }
        )
        res = lint(make_source(f"{case['id']}.md", case["text"], "md"), cfg)
        by_persona: dict[str, set[str]] = {}
        for d in res.diagnostics:
            for pid in d.metrics.get("personas", []):
                by_persona.setdefault(pid, set()).add(d.rule_id)
        exp = case["expect"]
        for k, val in exp.items():
            if k.endswith("_has"):
                pid = k.removesuffix("_has")
                missing = set(val) - by_persona.get(pid, set())
                if missing:
                    failures.append(f"luna_gate {case['id']} ({pid}): missing {sorted(missing)}")
            elif k.endswith("_silent") and val:
                pid = k.removesuffix("_silent")
                if by_persona.get(pid):
                    got = sorted(by_persona[pid])
                    failures.append(f"luna_gate {case['id']} ({pid}): expected silence, got {got}")
            elif k.endswith("_nonempty") and val:
                pid = k.removesuffix("_nonempty")
                if not by_persona.get(pid):
                    failures.append(
                        f"luna_gate {case['id']} ({pid}): expected finding, got silence"
                    )
    return len(cases), failures


def all_rules_smoke():
    """Verify enabling all 11 rules together completes cleanly on replay without errors."""
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.rules import REGISTRY
    from brainlint.rules.decider import RuleDecider
    from brainlint.sources import read_source

    case_path = sorted((ROOT / "golden").glob("*.yaml"))[0]
    sample_case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
    cfg = load_config(
        overrides={
            "lang": sample_case["language"],
            "decider": "code",
            "personas": sample_case["personas"],
            "concepts": sample_case["concepts"],
            "rules": {rid: {"enabled": True} for rid in REGISTRY},
            "llm": {
                "backend": "replay",
                "fixtures": str(ROOT / "fixtures/golden" / (case_path.stem + ".json")),
            },
        }
    )
    res = lint(
        read_source(str(ROOT / "golden" / sample_case["text"])), cfg, decider=RuleDecider(cfg)
    )
    return len(res.diagnostics)


def d9_matches(document, warnings, cfg, coverage):
    enabled = {rid for rid, rule in cfg.rules.items() if rule.enabled}
    matched, fallback = measure(document, warnings, [], enabled=enabled)
    if coverage is not None:
        coverage.add(document, warnings, cfg.rules, enabled, matched, fallback)
    return matched


def d9_metrics(coverage=None):
    from brainlint.config import load_config

    with (D9 / "marks.csv").open() as stream:
        marks = defaultdict(list)
        for row in csv.DictReader(stream):
            marks[row["document"]].append(row)
    counts = dict(exact=0, overlaps=0, warnings=0)
    bundle = REFERENCE / "runtime.tar.gz"
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == BUNDLE_SHA
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(bundle) as archive:
            archive.extractall(root, filter="data")
        manifest = json.loads((root / "manifest.json").read_bytes())
        assert len(marks) == len(manifest) == 12
        assert sum(len(rows) for rows in marks.values()) == 34
        assert sum(r["rule"] != "none" for rows in marks.values() for r in rows) == 32
        replay = partial(run, root=root, environment=os.environ, version="working", result_dir=root)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for name, warnings in pool.map(replay, manifest):
                document = yaml.safe_load((CORPUS / "annotations" / f"{name}.yaml").read_bytes())
                for index, (row, mark) in enumerate(
                    zip(marks[name], document["marks"], strict=True), 1
                ):
                    assert (index, mark["line"], mark["rule"], mark["question"]) == (
                        int(row["mark"]),
                        int(row["line"]),
                        row["rule"],
                        row["reader_question"],
                    )
                cfg = load_config(str(root / "configs" / f"{name}.yaml"))
                matched = d9_matches(document, warnings, cfg, coverage)
                counts["exact"] += len(matched["rule_line"])
                counts["overlaps"] += len(matched["overlap"])
                counts["warnings"] += len(warnings)
    return counts


def luna_golden_metrics():
    """Replay recorded decider: luna responses on all 30 golden cases offline (#381)."""
    from collections import Counter

    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.sources import read_source

    totals: dict[str, Counter] = defaultdict(Counter)
    cases = sorted((ROOT / "golden").glob("*.yaml"))
    assert len(cases) == 30
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(LUNA_GOLDENS_ARCHIVE) as archive:
            archive.extractall(root, filter="data")
        for case_path in cases:
            case = yaml.safe_load(case_path.read_text(encoding="utf-8"))
            cfg = load_config(
                overrides={
                    "lang": case["language"],
                    "decider": "luna",
                    "concepts": case.get("concepts") or {},
                    "personas": case["personas"],
                    "llm": {
                        "backend": "replay",
                        "fixtures": str(root / f"{case['id']}.json"),
                    },
                }
            )
            res = lint(read_source(str(case_path.parent / case["text"]), "markdown"), cfg)
            counts, _ = score_golden(case, res)
            for rule, counter in counts.items():
                totals[rule].update(counter)
    return {
        rule: dict(
            hits=totals[rule]["hit"],
            misses=totals[rule]["miss"],
            false_positives=totals[rule]["FP"],
        )
        for rule in sorted(set(PRIORITY) | totals.keys())
    }


def luna_d9_metrics(coverage=None):
    """Replay recorded decider: luna responses on all 12 D9 documents offline (#381)."""
    from brainlint.config import load_config
    from brainlint.linter import lint
    from brainlint.sources import read_source

    counts = dict(exact=0, overlaps=0, docs_hit=0, warnings=0)
    bundle = REFERENCE / "runtime.tar.gz"
    assert hashlib.sha256(bundle.read_bytes()).hexdigest() == BUNDLE_SHA
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        d9_root = root / "d9"
        rec_root = root / "rec"
        d9_root.mkdir()
        rec_root.mkdir()
        with tarfile.open(bundle) as archive:
            archive.extractall(d9_root, filter="data")
        with tarfile.open(LUNA_D9_ARCHIVE) as archive:
            archive.extractall(rec_root, filter="data")
        doc_configs = sorted((d9_root / "configs").glob("*.yaml"))
        assert len(doc_configs) == 12
        for cfg_path in doc_configs:
            doc_id = cfg_path.stem
            ann = yaml.safe_load((CORPUS / "annotations" / f"{doc_id}.yaml").read_bytes())
            cfg = load_config(
                str(cfg_path),
                overrides={
                    "decider": "luna",
                    "llm": {
                        "backend": "replay",
                        "fixtures": str(rec_root / f"{doc_id}.json"),
                    },
                    "rules": {
                        "LOD002": {"enabled": True},
                        "LOD003": {"enabled": True},
                        "MIS001": {"enabled": True},
                        "REF001": {"enabled": True},
                        "RED001": {"enabled": True},
                    },
                },
            )
            res = lint(read_source(str(CORPUS / f"{doc_id}.md"), "markdown"), cfg)
            warnings = [d.to_dict() for d in res.diagnostics]
            matched = d9_matches(ann, warnings, cfg, coverage)
            exact = len(matched["rule_line"])
            overlaps = len(matched["overlap"])
            counts["exact"] += exact
            counts["overlaps"] += overlaps
            counts["docs_hit"] += int(exact > 0 or overlaps > 0)
            counts["warnings"] += len(warnings)
    return counts


def regressions(previous, current):
    failures = []
    for section, label in (("luna_golden", "Luna"), ("golden", "Legacy code")):
        if section not in previous or section not in current:
            failures.append(f"{section}: missing baseline section")
            continue
        for rule in sorted(previous[section].keys() | current[section].keys()):
            old = previous[section].get(rule)
            new = current[section].get(rule)
            if old is None or new is None:
                failures.append(f"{label} {rule}: changed rule inventory")
            elif new["hits"] < old["hits"] or new["false_positives"] > old["false_positives"]:
                failures.append(f"{label} {rule}: {old} → {new}")
    if "luna_d9" in previous and "luna_d9" in current:
        for metric in ("exact", "overlaps", "docs_hit"):
            if current["luna_d9"][metric] < previous["luna_d9"][metric]:
                failures.append(
                    f"Luna D9 {metric}: {previous['luna_d9'][metric]} → "
                    f"{current['luna_d9'][metric]}"
                )
        if current["luna_d9"]["warnings"] > previous["luna_d9"]["warnings"]:
            failures.append(
                f"Luna D9 warnings: {previous['luna_d9']['warnings']} → "
                f"{current['luna_d9']['warnings']}"
            )
    else:
        failures.append("luna_d9: missing baseline section")
    for metric in ("exact", "overlaps"):
        if current["d9"][metric] < previous["d9"][metric]:
            failures.append(
                f"Legacy code D9 {metric}: {previous['d9'][metric]} → {current['d9'][metric]}"
            )
    return failures


def baseline_policy(current):
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return []
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    pr = event["pull_request"]
    tracked = [str(BASELINE), str(LUNA_GOLDENS_ARCHIVE), str(LUNA_D9_ARCHIVE)]
    diff = subprocess.run(
        [
            "git",
            "diff",
            "--quiet",
            pr["base"]["sha"] + "..." + pr["head"]["sha"],
            "--",
            *tracked,
        ]
    )
    if diff.returncode == 0:
        return []
    if diff.returncode != 1:
        diff.check_returncode()
    if current != json.loads(BASELINE.read_bytes()):
        return ["The changed baseline must match the measured scores."]
    if not re.search(r"(?im)^Quality baseline reason:[ \t]*\S[^\n]*", pr["body"] or ""):
        return [
            "Describe the baseline or Luna recording change in the PR body under "
            "'Quality baseline reason:'."
        ]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-baseline", action="store_true")
    args = parser.parse_args()
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ["BRAINLINT_OFFLINE"] = "1"
    cases = sorted((ROOT / "golden").glob("*.yaml"))
    assert len(cases) == 30
    luna_golden = luna_golden_metrics()
    luna_report, legacy_report = Coverage(), Coverage()
    luna_d9 = luna_d9_metrics(luna_report)
    totals = evaluate(cases)
    golden = {
        rule: dict(
            hits=totals[rule]["hit"],
            misses=totals[rule]["miss"],
            false_positives=totals[rule]["FP"],
        )
        for rule in sorted(set(PRIORITY) | totals.keys())
    }
    d9 = d9_metrics(legacy_report)
    luna_count, luna_failures = luna_gate()
    all_rules_diags = all_rules_smoke()
    current = {
        "luna_golden": luna_golden,
        "luna_d9": luna_d9,
        "golden": golden,
        "d9": d9,
    }
    if args.write_baseline:
        BASELINE.write_text(json.dumps(current, indent=2) + "\n")
    failures = (
        regressions(json.loads(BASELINE.read_bytes()), current)
        + baseline_policy(current)
        + luna_failures
    )
    lines = [
        "### Default `decider: luna` — Golden hard windows (30 cases, offline replay)",
        "",
        "| Rule | Hits | Misses | False positives |",
        "|---|---:|---:|---:|",
    ]
    for rule, row in luna_golden.items():
        lines.append(f"| {rule} | {row['hits']} | {row['misses']} | {row['false_positives']} |")
    lines.extend(
        [
            "",
            f"Default `decider: luna` D9 (12 documents): {luna_d9['exact']}/32 exact rule + line, "
            f"{luna_d9['overlaps']}/34 evidence overlaps, {luna_d9['docs_hit']}/12 docs hit, "
            f"{luna_d9['warnings']} warnings.",
            "",
            "### Legacy `decider: code` — Golden hard windows (30 cases)",
            "",
            "| Rule | Hits | Misses | False positives |",
            "|---|---:|---:|---:|",
        ]
    )
    for rule, row in golden.items():
        lines.append(f"| {rule} | {row['hits']} | {row['misses']} | {row['false_positives']} |")
    lines.extend(
        [
            "",
            f"Legacy `decider: code` D9 (12 documents): {d9['exact']}/32 exact rule + line, "
            f"{d9['overlaps']}/34 evidence overlaps, {d9['warnings']} warnings.",
            f"LunaDecider offline smoke cases: "
            f"{luna_count - len(luna_failures)}/{luna_count} passed; "
            f"all-11-rules smoke check ok ({all_rules_diags} diagnostics).",
            *luna_report.render("Luna"),
            *legacy_report.render("Legacy code"),
            *failures,
        ]
    )
    summary = "\n".join(lines) + "\n"
    print(summary)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a") as stream:
            stream.write(summary)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
