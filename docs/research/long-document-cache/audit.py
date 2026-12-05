"""Measure real offline lookups and separately project keys conditional on frozen observations."""

import argparse
import hashlib
import io
import json
import os
import statistics
import time
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from select_claims import select

from brainlint import cli
from brainlint.llm import OpenAIExtractor, ResponseCache

DOCS = {
    "airlint-reviewer-en-luna": (
        "en",
        3,
        "by default",
        "as its default",
        "only in tests",
        "Airlint supports US English by default.",
        "Airlint supports US English only in tests.",
    ),
    "brainlint-reviewer-ru-luna": (
        "ru",
        4,
        "Проект поддерживает",
        "Проект позволяет использовать",
        "Проект больше не поддерживает",
        "Проект поддерживает английский и русский языки.",
        "Проект больше не поддерживает английский и русский языки.",
    ),
}
CLAIMS = "CLAIMS READ SO FAR:\n"
RECENT = "\n\nTEXT READ SO FAR (last "


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def body_bytes(messages):
    return sum(len(m["content"].encode()) for m in messages)


def observe(path, config, lang):
    found, attempted, seen = [], [], {}
    key, get, extract = ResponseCache.key, ResponseCache.get, OpenAIExtractor.extract

    def make_key(model, messages, options, **version):
        k = key(model, messages, options, **version)
        seen[k] = (model, messages, options, version)
        return k

    def lookup(cache, k):
        entry = get(cache, k)
        attempted.append((k, bool(entry)))
        if entry:
            found.append(dict(key=k, args=seen[k], usage=entry["usage"], raw=entry["raw"]))
        return entry

    def record(extractor, sentence, context):
        count = len(found)
        result = extract(extractor, sentence, context)
        assert len(found) == count + 1
        found[-1].update(
            sid=sentence.id,
            section=sentence.section,
            span=sentence.span,
            text=sentence.text,
            claims=result.claims,
        )
        return result

    stdout, stderr = io.StringIO(), io.StringIO()
    started = time.perf_counter()
    with (
        patch.object(ResponseCache, "key", staticmethod(make_key)),
        patch.object(ResponseCache, "get", lookup),
        patch.object(OpenAIExtractor, "extract", record),
        redirect_stdout(stdout),
        redirect_stderr(stderr),
    ):
        code = cli.main(
            [
                "check",
                str(path),
                "--lang",
                lang,
                "--config",
                str(config),
                "--backend",
                "openai",
                "--format",
                "json",
            ]
        )
    seconds = time.perf_counter() - started
    report = json.loads(stdout.getvalue())
    if code == 2:
        assert "no cached response" in stderr.getvalue() and not report["texts"]
    else:
        assert code in (0, 1) and len(report["texts"]) == 1
    return found, dict(
        seconds=round(seconds, 4),
        status=code,
        hits=len(found),
        probes=len(attempted),
        complete=len(report["texts"]),
        first=next(((d["line"], d["rule_id"], d["message"]) for d in report["diagnostics"]), None),
        findings=[(d["line"], d["rule_id"], d["message"]) for d in report["diagnostics"]],
        request_keys=[k for k, _ in attempted],
    )


def project(rows, edit, replacements, mode):
    old, new, premise, changed, changed_claim = replacements
    source_claims = {}
    results = []
    cache = ResponseCache()
    start = time.perf_counter()
    for index, row in enumerate(rows, 1):
        model, messages, options, version = row["args"]
        user = messages[1]["content"]
        before, part = user.split(CLAIMS)
        claim_block, after = part.split(RECENT, 1)
        claims = (
            []
            if claim_block == "(none)"
            else [x.removeprefix("- ") for x in claim_block.splitlines()]
        )
        source = row["text"]
        if edit in ("equivalent", "change"):
            wording = new if edit == "equivalent" else premise
            # Modify only the edited sentence's echo in the recent/current source.
            if index in range(changed, changed + 4):
                after = after.replace(
                    rows[changed - 1]["text"], rows[changed - 1]["text"].replace(old, wording)
                )
            if index == changed:
                source = source.replace(old, wording)
        items = []
        for claim in claims:
            item = source_claims[claim]
            if edit == "change" and item["id"] == f"s{changed}" and claim == changed_claim[0]:
                item = item | {"text": changed_claim[1]}
            items.append(item)
        selected = items if mode == "all" else select(items, source)[mode]
        block = (
            "\n".join(
                "- " + (f"[{x['id']}] " if mode != "all" else "") + x["text"] for x in selected
            )
            or "(none)"
        )
        adjusted = [
            messages[0],
            messages[1] | {"content": before + CLAIMS + block + RECENT + after},
        ]
        k = cache.key(model, adjusted, options, **version)
        if mode == "all" and edit == "none":
            assert k == row["key"]
        results.append(
            dict(
                key=k,
                on_disk=cache.get(k) is not None,
                bytes=body_bytes(adjusted),
                claims=len(selected),
                ids=[x["id"] for x in selected],
            )
        )
        for claim in row["claims"]:
            source_claims.setdefault(claim, dict(id=row["sid"], section=row["section"], text=claim))
    return results, round(time.perf_counter() - start, 4)


def audit(name, spec, bundle, scratch):
    lang, n, old, new, negative, claim, newclaim = spec
    source = Path("corpus/ai-docs") / (name + ".md")
    text = source.read_text()
    cfg = bundle / "configs" / (name + ".yaml")
    rows, base = observe(source, cfg, lang)
    records = json.loads((bundle / "records" / (name + ".json")).read_bytes())["extractions"]
    assert len(rows) == len(records) and all(
        r["raw"] == v["raw"] for r, v in zip(rows, records, strict=True)
    )
    assert old in rows[n - 1]["text"] and claim in rows[n - 1]["claims"]
    s, e = rows[n - 1]["span"]
    runs = {"none": base}
    for label, replacement in [
        ("warm", old),
        ("whitespace", old.replace(" ", "  ", 1)),
        ("equivalent", new),
        ("change", negative),
    ]:
        path = scratch / (name + ".md")
        path.write_text(text[:s] + text[s:e].replace(old, replacement) + text[e:])
        prefix, runs[label] = observe(path, cfg, lang)
        expected = len(rows) if label in ("warm", "whitespace") else n - 1
        assert [r["key"] for r in prefix] == [r["key"] for r in rows[:expected]]
        assert runs[label]["complete"] == int(expected == len(rows))
    prefix_path = scratch / (name + ".md")
    prefix_path.write_text(text[: rows[n - 2]["span"][1]])
    _, runs["prefix_only"] = observe(prefix_path, cfg, lang)
    paired = list(
        zip(
            [body_bytes(r["args"][1]) for r in rows],
            [r["usage"]["input_tokens"] for r in rows],
            strict=True,
        )
    )
    slope, offset = statistics.linear_regression(*zip(*paired[::2], strict=True))
    error = statistics.mean(abs(slope * x + offset - y) for x, y in paired[1::2])
    outcomes = {}
    for mode in ("all", "section", "retrieval"):
        first = None
        for label in ("none", "equivalent", "change"):
            values, seconds = project(rows, label, (old, new, negative, n, (claim, newclaim)), mode)
            if mode == "all" and label != "none":
                assert values[n - 1]["key"] in runs[label]["request_keys"]
            if first is None:
                first = values
            keys = [r["key"] for r in values]
            same = [
                i
                for i, (a, b) in enumerate(zip(values, first, strict=True), 1)
                if a["key"] == b["key"]
            ]
            assert all(i in same for i in range(1, n))
            changed = [i for i in range(1, len(rows) + 1) if i not in same]
            outcomes[f"{mode}/{label}"] = dict(
                bytes=sum(r["bytes"] for r in values),
                estimated_input_tokens=round(sum(slope * r["bytes"] + offset for r in values)),
                max_bytes=max(r["bytes"] for r in values),
                selected=sum(r["claims"] for r in values),
                identical_after_edit=sum(i > n for i in same),
                disk_after_edit=sum(r["on_disk"] for r in values[n:]),
                first_changed=min(changed, default=None),
                last_changed=max(changed, default=None),
                seconds=seconds,
                keys_hash=digest("\n".join(keys)),
            )
    index = [
        dict(
            key=r["key"],
            usage=r["usage"],
            version=r["args"][3]["version"],
            sid=r["sid"],
            span=r["span"],
        )
        for r in rows
    ]
    stats = Counter()
    for r in rows:
        stats.update(r["usage"])
    for run in runs.values():
        run["requested_prefix_hash"] = digest("\n".join(run.pop("request_keys")))
    return dict(
        source_sha=digest(text),
        n=len(rows),
        edit=n,
        runs=runs,
        projection=outcomes,
        index=index,
        provider_usage=dict(stats),
        heldout_mean_absolute_tokens=round(error, 2),
        median_input=statistics.median(i["usage"]["input_tokens"] for i in index),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    os.environ.pop("OPENAI_API_KEY", None)
    with TemporaryDirectory() as tmp:
        result = {k: audit(k, spec, args.bundle, Path(tmp)) for k, spec in DOCS.items()}
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
