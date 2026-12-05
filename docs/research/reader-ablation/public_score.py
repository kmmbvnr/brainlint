"""Offline golden scoring on the baseline plus the valid #268 adapter, with no model calls."""

import argparse
import gzip
import json
import sqlite3
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import golden
import yaml

from brainlint import profile_priors

HERE = Path(__file__).resolve().parent


def summarize(rows):
    result = {}
    for key, hard in [("hard", True), ("inclusive", False)]:
        scores = golden.score(rows, hard)
        totals = {
            k: sum(r[k] for r in scores.values()) for k in ["tp", "fp", "fn", "gold", "predicted"]
        }
        for metric, denom in [("precision", "predicted"), ("recall", "gold")]:
            totals[metric] = totals["tp"] / totals[denom] if totals[denom] else None
        result[key] = {"per_rule": scores, "total": totals}
    return result


def evaluate(replies):
    arm_reports = {}
    source = golden.lint
    event_counts = {}
    for arm in "ABC":
        counts = Counter()

        def wrapper(src, config, *, arm=arm, counts=counts):
            case = Path(src.path).stem
            priors = None
            if arm != "A":
                entries = []
                for reader in config.require_personas().personas:
                    entries += replies[f"{case}_{reader.id}"]["entries"]
                priors = profile_priors.ProfileCache(
                    profile_priors.CacheFile.model_validate(
                        {"version": 1, "arm": arm, "entries": entries}
                    )
                )
            result = source(src, config, profile_priors=priors)
            for person in result.summary["reader_outcomes"]:
                for event in person.get("profile_priors", {}).get("events", []):
                    counts[(event["kind"], event["source"], event.get("status", ""))] += 1
            return result

        with patch.object(golden, "lint", wrapper):
            rows, misplaced = golden.run()
        assert not misplaced and len(rows) == 432
        arm_reports[arm] = rows
        event_counts[arm] = {"|".join(k): v for k, v in sorted(counts.items())}
    empty = {arm: Counter() for arm in "DEF"}
    transport = {arm: Counter() for arm in "DEF"}
    texts = {
        p.stem: [s["text"] for s in yaml.safe_load(p.read_bytes())["sentences"]]
        for p in (golden.ROOT / "tests/golden").glob("*.yaml")
    }
    for arm in "DEF":
        rows = []
        for r in arm_reports["A"]:
            response = replies[f"{r['case']}_{r['reader']}"]["arms"][arm][r["n"] - 1]
            assert response["sentence"] == f"s{r['n']}"
            rows.append(r | {"predicted": response["prediction"]})
            ans = response.get("answer", {})
            counts = transport[arm]
            counts["proposed_updates"] += len(ans.get("updates", []))
            counts["rejected_updates"] += len(response.get("rejected", []))
            counts["usable_none"] += not response.get("error") and ans.get("rule") == "none"
            counts["usable_warning"] += bool(response["prediction"])
            if response.get("error") == "unanchored relation":
                rel = ans["relation"]
                counts["sentence_text_in_id_and_literal_quote"] += (
                    rel["source_sentence"] in texts[r["case"]][: r["n"]]
                    and bool(rel["source_quote"])
                    and rel["source_quote"] in rel["source_sentence"]
                )
            if response.get("error"):
                empty[arm][response["error"]] += 1
        arm_reports[arm] = rows
    result = {arm: summarize(rows) for arm, rows in arm_reports.items()}
    expected = json.loads((HERE / "golden-baseline.json").read_bytes())
    for key in ("inclusive", "hard"):
        assert result["A"][key]["per_rule"] == expected[key]
    return {
        "arms": result,
        "prior_events": event_counts,
        "decision_errors": empty,
        "output_checks": transport,
        "prior_unavailable_batches": sum(len(r["prior_errors"]) for r in replies.values()),
        "reader_positions": 432,
        "hard_reader_positions": 373,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    archive = HERE / "public-golden-replies.json.gz"
    if args.directory.is_dir():
        data = {f.stem: json.loads(f.read_bytes()) for f in sorted(args.directory.glob("*.json"))}
        assert len(data) == 90
        archive.write_bytes(gzip.compress(json.dumps(data, ensure_ascii=False).encode(), mtime=0))
    else:
        data = json.loads(gzip.decompress(archive.read_bytes()))
    score = evaluate(data)
    database = args.directory / "requests.db"
    if database.exists():
        with sqlite3.connect(database) as db:
            score["usage"] = [
                dict(
                    zip(
                        (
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
                    "SELECT component,status,count(*),sum(input),sum(cached),sum(output),"
                    "sum(usd),sum(seconds) FROM calls GROUP BY component,status "
                    "ORDER BY component,status"
                )
            ]
    args.output.write_text(json.dumps(score, indent=2, ensure_ascii=False) + "\n")
