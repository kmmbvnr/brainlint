"""Inspect normal local-cache reads and canonical fixture replay on the original D9 passages."""

import argparse
import copy
import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from brainlint import cli
from brainlint.llm import OpenAIExtractor, ResponseCache
from brainlint.rules.decider import RuleDecider

CASES = {
    "tutorial-event-loop-en-terra": ("en", 22, 60),
    "tutorial-tls-handshake-ru-luna": ("ru", 23, 39),
}


def run(source, config, record, lang, target, first_line, backend, *, archive=False):
    text = source.read_text()
    args = [
        "check",
        str(source),
        "--config",
        str(config),
        "--backend",
        backend,
        "--lang",
        lang,
        "--format",
        "json",
    ]
    if backend == "replay":
        args += ["--fixtures", str(record)]
    key = ResponseCache.key
    get = ResponseCache.get
    extract = OpenAIExtractor.extract
    decide = RuleDecider.decide
    requests = {}
    response_keys = []
    trace = []
    current = None

    def request(model, messages, options, **kwargs):
        k = key(model, messages, options, **kwargs)
        if current in ("s1", f"s{target}"):
            user = messages[1]["content"]
            requests[k] = dict(
                sentence=current,
                version=kwargs.get("version"),
                key=k,
                vocabulary=user.split("VOCABULARY:\n", 1)[1].split("\n\n", 1)[0],
                watch=user.split("MISCONCEPTION WATCH LIST:\n", 1)[1].split("\n\n", 1)[0],
            )
        return k

    def lookup(cache, k):
        entry = get(cache, k)
        if k in requests:
            requests[k]["hit"] = bool(entry)
        if entry:
            response_keys.append(k)
        return entry

    def observe(self, s, c):
        nonlocal current
        current = s.id
        return extract(self, s, c)

    def decision(self, s, e, p, state):
        d = decide(self, s, e, p, state)
        if s.id == f"s{target}":
            trace.append(
                dict(
                    reader=p.id,
                    line=text.count("\n", 0, s.span[0]) + 1,
                    text=s.text,
                    used=[(r.concept, r.surface, int(state.level(r.concept))) for r in e.used],
                    overlays={k: int(state.level(k)) for k in p.overlay},
                    premises=[
                        (r.concept, r.stated_in_text, int(state.premise_level(r)))
                        for r in e.prerequisites
                    ],
                    candidates=[r.rule_id for r in d.candidates],
                )
            )
        return d

    stdout, stderr = io.StringIO(), io.StringIO()
    with (
        patch.object(ResponseCache, "key", staticmethod(request)),
        patch.object(ResponseCache, "get", lookup),
        patch.object(OpenAIExtractor, "extract", observe),
        patch.object(RuleDecider, "decide", decision),
        redirect_stdout(stdout),
        redirect_stderr(stderr),
    ):
        status = cli.main(args)
    report = json.loads(stdout.getvalue())
    if status == 2:
        assert "no cached response" in stderr.getvalue() and not report["texts"]
    else:
        assert status in (0, 1) and len(report["texts"]) == 1 and trace
    ds = [(d["line"], d["rule_id"], d["message"]) for d in report["diagnostics"]]
    return dict(
        status=status,
        trace=trace,
        requests=list(requests.values()),
        hits=len(response_keys),
        **({"resolved_keys": response_keys} if archive else {}),
        first=ds[:1],
        passage=next((d for d in ds if d[0] >= first_line), None),
    )


def audit(bundle, folder):
    result = {}
    for name, (lang, target, line) in CASES.items():
        original = yaml.safe_load((bundle / "configs" / (name + ".yaml")).read_bytes())
        informed = yaml.safe_load(
            (Path("qa/reports/334-paired-advice") / (name + "-informed.yaml")).read_bytes()
        )
        overlay = copy.deepcopy(original)
        overlay["personas"][0]["overlay"] = informed["personas"][0]["overlay"]
        known = overlay | {"concepts": informed["concepts"]}
        zero = copy.deepcopy(known)
        zero["personas"][0]["overlay"] = dict.fromkeys(informed["concepts"], 0)
        record = bundle / "records" / (name + ".json")
        item = json.loads(record.read_bytes())["extractions"][target - 1]
        out = {"target_raw": item["raw"], "archived_version": item["prompt_version"]}
        for title, settings in [
            ("stock", original),
            ("overlay_only", overlay),
            ("shared_zero", zero),
            ("shared_known", known),
            ("334_informed", informed),
        ]:
            config = folder / "reader.yaml"
            config.write_text(yaml.safe_dump(settings, allow_unicode=True))
            out[title] = {
                b: run(
                    Path("corpus/ai-docs") / (name + ".md"),
                    config,
                    record,
                    lang,
                    target,
                    line,
                    b,
                    archive=title == "stock" and b == "openai",
                )
                for b in ["openai", "replay"]
            }
        recorded = json.loads(record.read_bytes())["extractions"]
        for key, row in zip(out["stock"]["openai"]["resolved_keys"], recorded, strict=True):
            assert ResponseCache().get(key)["raw"] == row["raw"]
        result[name] = out
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--restore",
        type=Path,
        help="Restore public D9 responses in a new cache directory before running",
    )
    args = p.parse_args()
    if args.restore:
        args.restore.mkdir(exist_ok=False)
        os.environ["BRAINLINT_CACHE"] = str(args.restore)
        cache = ResponseCache()
        saved = json.loads(Path(__file__).with_name("historical.json").read_bytes())
        for name, doc in saved.items():
            archived = json.loads((args.bundle / "records" / (name + ".json")).read_bytes())[
                "extractions"
            ]
            for k, row in zip(doc["stock"]["openai"]["resolved_keys"], archived, strict=True):
                cache.put(k, {"raw": row["raw"]})
    os.environ["BRAINLINT_OFFLINE"] = "1"
    os.environ.pop("OPENAI_API_KEY", None)
    with TemporaryDirectory() as folder:
        output = audit(args.bundle, Path(folder))
    args.output.write_text(json.dumps(output, ensure_ascii=False, sort_keys=True) + "\n")
