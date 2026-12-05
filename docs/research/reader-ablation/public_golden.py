"""Public-only #265 golden inventory and metered decision blocks. Run from repository root."""

import argparse
import hashlib
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import openai
import yaml
from decisions import RULES, apply_updates, request, validate_advice
from meter import Meter
from priors import context, entries, first_encounters, make_request

HERE = Path(__file__).resolve().parent
BASE = "efb0d312ed812c3d4fdbe6c6bb283eb7b1459c7b"
POLICY = "325bf47"
WORK = Path("/private/tmp/bl265-public-goldens")
FIELDS = {
    "role",
    "introduced",
    "used",
    "questions_opened",
    "questions_closed",
    "prerequisites",
    "claims",
    "misconceptions",
}
ENABLED = [r for r in RULES if r != "RED002"]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(revision, path):
    return subprocess.check_output(["git", "show", revision + ":" + path])


def inventory():
    materials = json.loads(blob(POLICY, "docs/research/reader-ablation/materials.json"))
    for f in ["decisions.py", "examples.json", "meter.py", "priors.py"]:
        assert (HERE / f).read_bytes() == blob(POLICY, "docs/research/reader-ablation/" + f)
    docs = {}
    sources = {}
    for path, sha in materials["file_sha256"].items():
        if not re.fullmatch(r"tests/golden/(en|ru)-[\w-]+\.yaml", path):
            continue
        name = Path(path).stem
        cfgblob = blob(BASE, path)
        assert digest(cfgblob) == sha
        cfg = yaml.safe_load(cfgblob)
        source = f"tests/golden/{name}.md"
        assert cfg["text"] == Path(source).name
        raw = blob(BASE, source)
        assert digest(raw) == materials["file_sha256"][source]
        fixture = f"tests/fixtures/golden/{name}.json"
        rec = blob(BASE, fixture)
        observations = []
        for row in json.loads(rec)["extractions"]:
            obs = {k: v for k, v in row["extraction"].items() if k in FIELDS}
            assert row["text"] in raw.decode()
            observations.append({"text": row["text"], "extraction": obs})
        readers = []
        for p in cfg["personas"]:
            readers.append(
                {
                    k: p[k]
                    for k in ("id", "stereotype", "goal", "overlay", "misconceptions")
                    if k in p
                }
            )
        docs[name] = {"lang": cfg["language"], "readers": readers, "rows": observations}
        sources[name] = {path: sha, source: digest(raw), fixture: digest(rec)}
    assert len(docs) == 30 and sum(len(c["rows"]) * len(c["readers"]) for c in docs.values()) == 432
    evidence = {
        "repository": "https://github.com/kmmbvnr/brainlint",
        "base": BASE,
        "prompt_revision": POLICY,
        "sources": sources,
        "examples": materials["example_sha256"],
        "decisions": 1296,
        "prior_batches": 0,
        "slots": [],
    }
    for name, c in sorted(docs.items()):
        for reader in c["readers"]:
            seen = set()
            for n, r in enumerate(c["rows"], 1):
                items = first_encounters(r["extraction"], r["text"], reader, seen)
                evidence["prior_batches"] += bool(items)
                evidence["slots"].append([name, reader["id"], n, len(items), ["D", "E", "F"]])
    return docs, evidence


def invoke(meter, component, params):
    try:
        response = meter.call(component, params)
        return json.loads(response.output_text)
    except openai.BadRequestError:
        return {"request_rejected": True}
    except ValueError as error:
        return {"request_rejected": True} if str(error) == "BadRequestError" else {}
    except (KeyError, TypeError):
        return {}


def decision_chain(meter, arm, reader, case, per_step):
    state = {}
    prefix = []
    out = []
    blocked = False
    profile = {**context(reader, case["lang"]), "overlay": reader.get("overlay", {})}
    for j, row in enumerate(case["rows"]):
        current = {"id": f"s{j + 1}", "text": row["text"]}
        if blocked:
            out.append(
                {
                    "sentence": current["id"],
                    "error": "dependent on rejected request",
                    "prediction": [],
                }
            )
            continue
        inferred = {f"p{i + 1}": item for i, item in enumerate(per_step[j])}
        params = request(
            arm,
            profile,
            prefix,
            current,
            row["extraction"],
            inferred,
            state,
            ENABLED,
            j + 1 == len(case["rows"]),
        )
        ans = invoke(meter, arm, params)
        blocked = bool(ans.get("request_rejected"))
        outrow = {"sentence": current["id"], "answer": ans, "prediction": []}
        if {"rule", "quote", "reason", "edit", "updates"} <= ans.keys():
            error = validate_advice(ans, current, prefix, ENABLED, inferred)
            state, rejected = apply_updates(state, current, ans["updates"])
            outrow.update(error=error, rejected=rejected, accepted=state)
            if not error and ans["rule"] != "none":
                outrow["prediction"] = [ans["rule"]]
        else:
            outrow["error"] = "request rejected" if blocked else "unavailable"
        prefix.append(current)
        out.append(outrow)
    return out


def one_reader(meter, name, case, reader):
    seen = set()
    accepted = []
    per_step = []
    errors = []
    prof = context(reader, case["lang"])
    for j, row in enumerate(case["rows"]):
        items = first_encounters(row["extraction"], row["text"], reader, seen)
        if items:
            ans = invoke(meter, "priors", make_request(prof, items))
            try:
                accepted.extend(entries(prof, items, ans["items"]))
            except (KeyError, ValueError, TypeError):
                errors.append(j + 1)
        per_step.append(list(accepted))
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            a: pool.submit(decision_chain, meter, a, reader, case, per_step)
            for a in ("D", "E", "F")
        }
        arms = {a: f.result() for a, f in futures.items()}
    dest = WORK / (name + "_" + reader["id"] + ".json")
    dest.write_text(
        json.dumps({"entries": accepted, "prior_errors": errors, "arms": arms}, ensure_ascii=False)
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--block", type=int, choices=range(1, 16))
    args = parser.parse_args()
    docs, inv = inventory()
    frozen = HERE / "public-golden-inventory.json"
    if args.block is None:
        frozen.write_text(json.dumps(inv, indent=2) + "\n")
        return
    if json.loads(frozen.read_bytes()) != inv:
        raise ValueError("public inventory changed")
    if (
        os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != "https://api.openai.com/v1"
    ):
        raise ValueError("unexpected destination")
    meter = Meter(WORK, "golden")
    names = [n for n in sorted(docs) if int(n.split("-")[1]) == args.block]
    assert len(names) == 2 and {docs[n]["lang"] for n in names} == {"en", "ru"}
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [
            pool.submit(one_reader, meter, n, docs[n], r) for n in names for r in docs[n]["readers"]
        ]
        for j in jobs:
            j.result()


if __name__ == "__main__":
    main()
