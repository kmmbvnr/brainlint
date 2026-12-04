"""Offline by default. Use --record only for the fixed public #111 study."""

import argparse
import json
import os
from itertools import chain, groupby
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

import yaml

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.goals import MODEL, DecisionsBackend, request_key
from brainlint.linter import analyze
from brainlint.llm import ResponseCache
from brainlint.sources import make_source
from scripts.compare_deciders import GOLDEN, ROOT, replay
from scripts.record_decisions import decision_cost

DATA = ROOT / "docs/research/reader-selection"
RECORDS = DATA / "responses.jsonl"


def original(case):
    blocks = []
    rows = []
    for section in case["sections"]:
        blocks.append("# " + section["heading"])
        if "fence" in section:
            blocks.append("```text\n" + section["fence"] + "\n```")
        for row in section["rows"]:
            text = row["text"]
            ext = {"role": row["role"], "claims": [] if row.get("open") else [text]}
            if row.get("intro"):
                ext["introduced"] = [
                    {"concept": "topic", "surface": case["concept"], "named": True}
                ]
            if row.get("open"):
                ext["questions_opened"] = [{"id": f"s{len(rows) + 1}.q1", "text": text}]
            if row.get("close") or row.get("closeId"):
                ext["questions_closed"] = [row.get("closeId", "s1.q1")]
            rows.append({"text": text, "extraction": ext})
            blocks.append(text)
    source = make_source(case["id"], "\n\n".join(blocks), "markdown")
    readers = [
        dict(
            id=name,
            stereotype=name,
            overlay={"topic": prior},
            load_ceiling=3,
            informativeness_floor=0,
            goal="Understand the document's practical or explanatory point.",
        )
        for name, prior in [("target", 0), ("expert", 2)]
    ]
    config = load_config(
        overrides={
            "lang": case["id"][:2],
            "personas": readers,
            "concepts": {"topic": {"label": case["concept"]}},
        }
    )
    return analyze(source, config, ReplayExtractor(ReplayFixture(extractions=rows)))


def documents():
    for case in json.loads((DATA / "cases.json").read_text()):
        yield case["id"], original(case)
    extra = json.loads((DATA / "fence.json").read_text())
    yield extra["id"], original(extra)
    for prefix in ("en-07", "ru-07"):
        (path,) = GOLDEN.glob(prefix + "-*.yaml")
        yield prefix, replay(yaml.safe_load(path.read_text())).analysis


def sections_of(analysis):
    groups = []
    for _, steps in groupby(analysis.steps, key=lambda step: step.sentence.section):
        items = []
        for step in steps:
            s, e = step.sentence, step.extraction
            # One citable item per source sentence, with all extracted claims.
            if e.claims or e.role.value == "instruction":
                items.append(dict(id=s.id, source=s.text, claims=e.claims, role=e.role.value))
        groups.append(items)
    return groups


def select(pool, reader, limit, tag, records, live, cache):
    if not pool:
        return []
    body = {
        "model": MODEL,
        "input": json.dumps(
            {"reader": reader, "candidates": pool, "budget": limit}, ensure_ascii=False
        ),
        "questions": [
            {
                "name": item["id"],
                "type": "predicate",
                "instructions": f"Should {item['id']} occupy one of the {limit} takeaway slots "
                "for this reader, given the "
                "evidence so far? Prefer the central action and reason "
                "or observed result and limits. "
                "Exclude speculative future work and incidental details. Abstention is allowed.",
            }
            for item in pool
        ],
    }
    key = request_key(body)
    existing = records.get(tag)
    if existing and existing["key"] != key:
        raise ValueError(f"Request drift: {tag}")
    if not existing and not live:
        raise ValueError(f"Missing recording: {tag}")
    if not existing:
        from openai import OpenAI

        reserve = (2048 + len(json.dumps(body).encode())) * 0.125e-6
        if sum(decision_cost(r["response"]["usage"]) for r in records.values()) + reserve > 0.50:
            raise ValueError("Issue budget exhausted")
        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], max_retries=0, timeout=45)
    backend = DecisionsBackend(
        load_config().llm["pricing"],
        client=None if existing else client,
        recordings={key: existing["response"]} if existing else None,
    )
    backend.cache = ResponseCache(cache / tag)
    start = monotonic()
    scores = backend.answers(body, [x["id"] for x in pool], tag)
    if not existing:
        entry = dict(
            tag=tag,
            key=key,
            ms=round(1000 * (monotonic() - start)),
            response=backend.responses[key],
        )
        with RECORDS.open("a") as output:
            print(json.dumps(entry, separators=(",", ":")), file=output)
        records[tag] = entry
    eligible = [x for x in pool if scores[x["id"]] is not None and scores[x["id"]] >= 0.5]
    return sorted(eligible, key=lambda x: (-scores[x["id"]], int(x["id"][1:])))[:limit]


def run(live):
    records = (
        {r["tag"]: r for r in map(json.loads, RECORDS.read_text().splitlines())}
        if RECORDS.exists()
        else {}
    )
    results = []
    with TemporaryDirectory() as tmp:
        for doc, analysis in documents():
            groups = sections_of(analysis)
            for out in analysis.reader_outcomes:
                who = out["reader"]
                if who not in ("expert", "target") and doc not in ("en-07", "ru-07"):
                    continue
                if doc in ("en-07", "ru-07") and who == "target":
                    continue
                persona = next(p for p in analysis.personas.personas if p.id == who)
                reader = persona.model_dump(mode="json")
                row = dict(
                    doc=doc,
                    reader=who,
                    code=[x["sentence"] for x in out["takeaways"]],
                    candidates=[[i["id"] for i in g] for g in groups],
                    learned=out["learned"],
                    open=out["open_questions"],
                    runs={},
                )
                for rep in (1, 2):
                    for arm in ("final", "incremental"):
                        batches = (
                            groups if arm == "incremental" else [list(chain.from_iterable(groups))]
                        )
                        retained = []
                        trace = []
                        for n, batch in enumerate(batches):
                            tag = f"{doc}_{who}_{rep}_{arm}_{n}"
                            retained = select(
                                retained + batch, reader, 2, tag, records, live, Path(tmp)
                            )
                            trace.append([x["id"] for x in retained])
                        row["runs"][f"{arm}{rep}"] = trace
                if doc == "en-pilot" and who == "target":
                    retained = []
                    for n, batch in enumerate(groups):
                        retained = select(
                            retained + batch,
                            reader,
                            1,
                            f"sensitivity_{n}",
                            records,
                            live,
                            Path(tmp),
                        )
                        row.setdefault("one_slot", []).append([x["id"] for x in retained])
                if doc == "en-map" and who == "target":
                    # Intervention: force the early shoreline observation to survive until
                    # the second section, keeping the later candidates and reader fixed.
                    chosen = select(
                        groups[0] + groups[1],
                        reader,
                        2,
                        "map_force_retain",
                        records,
                        live,
                        Path(tmp),
                    )
                    row["forced_retention"] = [x["id"] for x in chosen]
                if doc == "ru-tray" and who == "target":
                    retained = []
                    for n, batch in enumerate(groups):
                        retained = select(
                            retained + batch,
                            reader,
                            1,
                            f"tray_one_slot_{n}",
                            records,
                            live,
                            Path(tmp),
                        )
                        row.setdefault("one_slot", []).append([x["id"] for x in retained])
                results.append(row)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    run(parser.parse_args().record)
