"""Public-only #265 D9 inventory, prefix decisions and resumable local journals."""

import argparse
import io
import json
import os
import re
import sqlite3
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from decisions import apply_updates, request, validate_advice
from meter import Meter
from priors import context, entries, first_encounters, make_request
from public_golden import ENABLED, FIELDS, POLICY, blob, digest, invoke

from brainlint.sources import make_source
from brainlint.splitter import split_source

HERE = Path(__file__).resolve().parent
WORK = Path("/private/tmp/bl265-public-d9")
LEDGER = Path("/private/tmp/bl265-public-goldens")
REV = "4bc5ee7"
ARCHIVE = "qa/reports/d9-evaluation/runtime.tar.gz"
BLOCK = {"tutorial-db-index-en-luna", "tutorial-tls-handshake-ru-luna"}
ARMS = ("D", "E", "F")


def inventory():
    data = blob(REV, ARCHIVE)
    assert digest(data) == "9ce71f9ffe2b8522c3da3dd87bc64cce7f87872c7425076f2d17104790077bde"
    sources = {}
    cases = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:

        def member(path):
            return archive.extractfile(path).read()

        manifest = json.loads(member("manifest.json"))
        for row in manifest:
            name = row["id"]
            assert re.fullmatch(
                r"(airlint-reviewer|brainlint-reviewer|tutorial-[a-z-]+)-(en|ru)-(luna|terra|astra)",
                name,
            )
            source_path = f"corpus/ai-docs/{name}.md"
            source = blob(REV, source_path)
            assert digest(source) == row["sha256"]
            config_path = f"configs/{name}.yaml"
            record_path = f"records/{name}.json"
            config_bytes, record_bytes = member(config_path), member(record_path)
            config, record = yaml.safe_load(config_bytes), json.loads(record_bytes)
            assert record["source"] == source_path and len(config["personas"]) == 1
            reader = config["personas"][0]
            reader = {
                k: reader[k]
                for k in ("stereotype", "goal", "overlay", "misconceptions")
                if k in reader
            }
            lang = row["language"]
            assert lang in ("en", "ru") and lang == record["recorded_with"]["lang"]
            _, sentences = split_source(make_source(source_path, source.decode(), "markdown"))
            positions = []
            for s, ext in zip(sentences, record["extractions"], strict=True):
                assert s.text == ext["text"]
                obs = {k: v for k, v in ext["extraction"].items() if k in FIELDS}
                positions.append(
                    {
                        "text": s.text,
                        "obs": obs,
                        "line": source.decode().count("\n", 0, s.span[0]) + 1,
                    }
                )
            assert len(positions) == row["sentences"]
            cases[name] = {"reader": reader, "lang": lang, "positions": positions}
            projection = json.dumps(cases[name], ensure_ascii=False)
            assert not re.search(
                r"/(?:Users/|private/(?:tmp|var)/)|sk-proj-[A-Za-z0-9_-]{20,}", projection
            )
            sources[name] = {
                "markdown": [source_path, digest(source)],
                "profile": [config_path, digest(config_bytes)],
                "record": [record_path, digest(record_bytes)],
                "exact_projection": digest(projection.encode()),
                "positions": len(positions),
            }
    assert len(cases) == 12 and sum(len(v["positions"]) for v in cases.values()) == 1056
    hashes = {}
    for f in ("priors.py", "decisions.py", "examples.json", "meter.py"):
        raw = (HERE / f).read_bytes()
        assert raw == blob(POLICY, "docs/research/reader-ablation/" + f)
        hashes[f] = digest(raw)
    return cases, {
        "revision": REV,
        "bundle": [ARCHIVE, digest(data)],
        "prompt_revision": POLICY,
        "policy_files": hashes,
        "sources": sources,
    }


def run_case(name, case, meter, limit):
    path = WORK / (name + ".json")
    outputs = json.loads(path.read_bytes()) if path.exists() else []
    state = {arm: {} for arm in ARMS}
    blocked = set()
    prefix = []
    seen = set()
    accepted = []
    prof = context(case["reader"], case["lang"])
    profile = {**prof, "overlay": case["reader"].get("overlay", {})}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for j, row in enumerate(case["positions"][:limit]):
            current = {"id": f"s{j + 1}", "text": row["text"]}
            items = first_encounters(row["obs"], current["text"], case["reader"], seen)
            if j < len(outputs):
                record = outputs[j]
                accepted.extend(record["entries"])
            else:
                new = []
                prior_error = None
                if items:
                    response = invoke(meter, "d9-priors", make_request(prof, items))
                    try:
                        new = entries(prof, items, response["items"])
                    except (KeyError, ValueError, TypeError):
                        prior_error = "unavailable"
                accepted.extend(new)
                inferred = {f"p{i + 1}": item for i, item in enumerate(accepted)}
                jobs = {}
                for arm in ARMS:
                    if arm not in blocked:
                        params = request(
                            arm,
                            profile,
                            prefix,
                            current,
                            row["obs"],
                            inferred,
                            state[arm],
                            ENABLED,
                            j + 1 == len(case["positions"]),
                        )
                        jobs[arm] = pool.submit(invoke, meter, "d9-" + arm, params)
                record = {
                    "sentence": current["id"],
                    "line": row["line"],
                    "entries": new,
                    "prior_error": prior_error,
                    "arms": {},
                }
                for arm in ARMS:
                    ans = jobs[arm].result() if arm in jobs else {}
                    if arm in blocked:
                        error = "dependent on rejected request"
                    elif ans.get("request_rejected"):
                        error = "request rejected"
                    elif not {"rule", "quote", "reason", "edit", "updates"} <= ans.keys():
                        error = "unavailable"
                    else:
                        error = validate_advice(ans, current, prefix, ENABLED, inferred)
                    record["arms"][arm] = {"answer": ans, "error": error}
                outputs.append(record)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(outputs, ensure_ascii=False))
                tmp.replace(path)
            for arm, data in record["arms"].items():
                if data["error"] == "request rejected":
                    blocked.add(arm)
                state[arm], _ = apply_updates(
                    state[arm], current, data["answer"].get("updates", [])
                )
            prefix.append(current)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("inventory", "block", "remaining"))
    args = p.parse_args()
    cases, manifest = inventory()
    inventory_path = HERE / "public-d9-inventory.json"
    if args.mode == "inventory":
        inventory_path.write_text(json.dumps(manifest, indent=2) + "\n")
    else:
        assert json.loads(inventory_path.read_bytes()) == manifest
        assert (
            os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            == "https://api.openai.com/v1"
        )
        assert (LEDGER / "requests.db").is_file()
        with sqlite3.connect(LEDGER / "requests.db") as db:
            assert (
                db.execute("select sum(usd) from calls where stage='golden'").fetchone()[0] >= 0.318
            )
        WORK.mkdir(exist_ok=True)
        meter = Meter(LEDGER, "d9")
        with ThreadPoolExecutor(max_workers=6) as pool:
            jobs = [
                pool.submit(
                    run_case, n, c, meter, 4 if args.mode == "block" else len(c["positions"])
                )
                for n, c in cases.items()
                if args.mode != "block" or n in BLOCK
            ]
            for job in jobs:
                job.result()
