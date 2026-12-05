"""Offline D9 scoring for all six #265 arms (A-F) against the frozen #261 marks."""

from __future__ import annotations

import argparse
import gzip
import json
import sqlite3
import sys
import tarfile
from collections import Counter
from pathlib import Path

import yaml

from brainlint import profile_priors
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from brainlint.splitter import split_source

HERE = Path(__file__).resolve().parent
ROOT = next(
    p for p in (HERE.parents[2], Path.cwd()) if (p / "qa/reports/d9-evaluation/score.py").is_file()
)
sys.path.insert(0, str(ROOT / "qa/reports/d9-evaluation"))
from score import measure  # noqa: E402

ARCHIVE = HERE / "public-d9-replies.json.gz"
BUNDLE = ROOT / "qa/reports/d9-evaluation/runtime.tar.gz"
CORPUS = ROOT / "corpus/ai-docs"
ALL_TEN_RULES = {
    r: {"enabled": True}
    for r in (
        "LOD001",
        "LOD002",
        "LOD003",
        "MEM001",
        "RED001",
        "MIS001",
        "QUD001",
        "QUD002",
        "QUD003",
        "REF001",
    )
}


def load_bundle():
    docs = {}
    with tarfile.open(BUNDLE, "r:gz") as tar:
        manifest = json.loads(tar.extractfile("manifest.json").read())
        for row in manifest:
            name = row["id"]
            source_text = (CORPUS / f"{name}.md").read_text(encoding="utf-8")
            config_data = yaml.safe_load(tar.extractfile(f"configs/{name}.yaml").read())
            record_data = json.loads(tar.extractfile(f"records/{name}.json").read())
            ann = yaml.safe_load((CORPUS / "annotations" / f"{name}.yaml").read_bytes())
            docs[name] = {
                "meta": row,
                "source_text": source_text,
                "config": config_data,
                "record": record_data,
                "annotation": ann,
            }
    return manifest, docs


def pack_work(work_dir: Path) -> dict:
    inventory = json.loads((HERE / "public-d9-inventory.json").read_bytes())
    packed = {}
    for name in inventory["sources"]:
        priors_path = work_dir / "priors" / f"{name}.json"
        arms_path = work_dir / f"{name}.json"
        packed[name] = {
            "priors": json.loads(priors_path.read_bytes()) if priors_path.exists() else [],
            "positions": json.loads(arms_path.read_bytes()) if arms_path.exists() else [],
        }
    return packed


def diag_to_warning(d) -> dict:
    return {
        "rule_id": d.rule_id,
        "line": d.line,
        "start": d.start,
        "end": d.end,
        "message": d.message,
        "metrics": d.metrics,
    }


def model_warnings(
    source_text: str, sentences, positions: list[dict], arm: str
) -> tuple[list[dict], Counter]:
    warnings = []
    stats = Counter()
    for sentence, rec in zip(sentences, positions, strict=True):
        arm_data = rec["arms"].get(arm)
        if not arm_data:
            stats["missing_position"] += 1
            continue
        ans = arm_data.get("answer") or {}
        err = arm_data.get("error")
        stats["proposed_updates"] += len(ans.get("updates", []))
        if err:
            stats[f"error:{err}"] += 1
            continue
        rule = ans.get("rule")
        if rule == "none":
            stats["usable_none"] += 1
            continue
        stats["usable_warning"] += 1
        quote = ans.get("quote") or sentence.text
        start, end = sentence.span
        pos = source_text.find(quote, start, end)
        q_start, q_end = (pos, pos + len(quote)) if pos >= 0 else (start, end)
        line = source_text.count("\n", 0, q_start) + 1
        warnings.append(
            {
                "rule_id": rule,
                "line": line,
                "start": q_start,
                "end": q_end,
                "message": f"{ans.get('reason', '')} {ans.get('edit', '')}".strip(),
                "metrics": {"evidence": {"target": [{"quote": quote}]}},
            }
        )
    return warnings, stats


def evaluate(packed: dict, tmp_records_dir: Path) -> dict:
    manifest, docs = load_bundle()
    tmp_records_dir.mkdir(parents=True, exist_ok=True)
    arms_out = {arm: {"per_doc": {}, "totals": Counter()} for arm in "ABCDEF"}
    prior_events = {arm: Counter() for arm in "BC"}
    def_stats = {arm: Counter() for arm in "DEF"}

    for row in manifest:
        name = row["id"]
        doc = docs[name]
        source_text = doc["source_text"]
        src = make_source(f"corpus/ai-docs/{name}.md", source_text, "markdown")
        _, sentences = split_source(src)
        rec_file = tmp_records_dir / f"{name}.json"
        rec_file.write_text(json.dumps(doc["record"], ensure_ascii=False), encoding="utf-8")

        all_entries = []
        for pair in packed[name]["priors"]:
            all_entries.extend(pair[0])

        for arm in "ABC":
            cfg_data = dict(doc["config"])
            cfg_data["lang"] = row["language"]
            cfg_data["rules"] = ALL_TEN_RULES
            cfg_data["llm"] = {"backend": "replay", "fixtures": str(rec_file)}
            cfg = load_config(overrides=cfg_data)
            priors_cache = None
            if arm != "A":
                priors_cache = profile_priors.ProfileCache(
                    profile_priors.CacheFile.model_validate(
                        {"version": 1, "arm": arm, "entries": all_entries}
                    )
                )
            res = lint(src, cfg, decider=RuleDecider(cfg), profile_priors=priors_cache)
            if arm != "A":
                for person in res.summary["reader_outcomes"]:
                    for ev in person.get("profile_priors", {}).get("events", []):
                        prior_events[arm][
                            f"{ev['kind']}|{ev['source']}|{ev.get('status', '')}"
                        ] += 1
            ws = [diag_to_warning(d) for d in res.diagnostics]
            matched, fallback = measure(doc["annotation"], ws, [])
            first = (
                {"line": ws[0]["line"], "rule_id": ws[0]["rule_id"], "message": ws[0]["message"]}
                if ws
                else None
            )
            doc_row = {
                "positions": len(sentences),
                "marks": len(doc["annotation"]["marks"]),
                "warnings": len(ws),
                "rule_line": len(matched["rule_line"]),
                "overlap": len(matched["overlap"]),
                "line_fallback": len(fallback),
                "first_warning": first,
                "matched_rule_line": matched["rule_line"],
                "matched_overlap": matched["overlap"],
            }
            arms_out[arm]["per_doc"][name] = doc_row
            arms_out[arm]["totals"]["positions"] += len(sentences)
            arms_out[arm]["totals"]["warnings"] += len(ws)
            arms_out[arm]["totals"]["rule_line"] += len(matched["rule_line"])
            arms_out[arm]["totals"]["overlap"] += len(matched["overlap"])
            arms_out[arm]["totals"]["quiet_docs"] += int(len(ws) == 0)

        positions = packed[name]["positions"]
        for arm in "DEF":
            ws, stats = model_warnings(source_text, sentences, positions, arm)
            def_stats[arm].update(stats)
            matched, fallback = measure(doc["annotation"], ws, [])
            first = (
                {"line": ws[0]["line"], "rule_id": ws[0]["rule_id"], "message": ws[0]["message"]}
                if ws
                else None
            )
            doc_row = {
                "positions": len(positions),
                "marks": len(doc["annotation"]["marks"]),
                "warnings": len(ws),
                "rule_line": len(matched["rule_line"]),
                "overlap": len(matched["overlap"]),
                "line_fallback": len(fallback),
                "first_warning": first,
                "matched_rule_line": matched["rule_line"],
                "matched_overlap": matched["overlap"],
                "stats": dict(stats),
            }
            arms_out[arm]["per_doc"][name] = doc_row
            arms_out[arm]["totals"]["positions"] += len(positions)
            arms_out[arm]["totals"]["warnings"] += len(ws)
            arms_out[arm]["totals"]["rule_line"] += len(matched["rule_line"])
            arms_out[arm]["totals"]["overlap"] += len(matched["overlap"])
            arms_out[arm]["totals"]["quiet_docs"] += int(len(ws) == 0)

    return {
        "documents": len(manifest),
        "positions_total": 1056,
        "marks_total": 34,
        "labeled_marks": 32,
        "enabled_marks": 26,
        "arms": {
            arm: {"totals": dict(data["totals"]), "per_doc": data["per_doc"]}
            for arm, data in arms_out.items()
        },
        "prior_events": {arm: dict(sorted(c.items())) for arm, c in prior_events.items()},
        "decision_stats": {arm: dict(sorted(c.items())) for arm, c in def_stats.items()},
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", type=Path, help="Pack live work directory into archive first")
    p.add_argument("--ledger", type=Path, help="Read usage stats from requests.db")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.work and args.work.is_dir():
        packed = pack_work(args.work)
        ARCHIVE.write_bytes(gzip.compress(json.dumps(packed, ensure_ascii=False).encode(), mtime=0))
    else:
        packed = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        result = evaluate(packed, Path(tmp))
    if args.ledger and (args.ledger / "requests.db").is_file():
        with sqlite3.connect(args.ledger / "requests.db") as db:
            result["usage"] = [
                dict(
                    zip(
                        (
                            "stage",
                            "component",
                            "status",
                            "calls",
                            "input",
                            "cached",
                            "output",
                            "usd",
                            "call_seconds",
                        ),
                        r,
                        strict=True,
                    )
                )
                for r in db.execute(
                    "SELECT stage,component,status,count(*),sum(input),sum(cached),sum(output),"
                    "sum(usd),sum(seconds) FROM calls GROUP BY stage,component,status "
                    "ORDER BY stage,component,status"
                )
            ]
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
