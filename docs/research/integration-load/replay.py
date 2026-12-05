"""Replay ordinary CLI diagnostics and capture the quantities used at each decision."""

import argparse
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import yaml

from brainlint import cli
from brainlint.rules.decider import RuleDecider


def replay(source, record, config, language):
    text = source.read_text()
    rows = []
    decisions = []
    original = RuleDecider.decide

    def capture(decider, sentence, extraction, persona, state):
        refs = decider.terms.loaded_refs(sentence, extraction, state)
        levels = {}
        for cid in extraction.concept_ids():
            prior = state.concepts.get(cid)
            levels[cid] = dict(
                level=int(state.level(cid)),
                cold=bool(prior and prior.cold),
                activation=prior.activation if prior else None,
                last_seen=prior.last_seen if prior else None,
                taught=bool(prior and prior.taught),
            )
        decision = original(decider, sentence, extraction, persona, state)
        rows.append(
            dict(
                sentence=sentence.id,
                line=text.count("\n", 0, sentence.span[0]) + 1,
                source=sentence.text,
                reader=persona.id,
                role=extraction.role,
                introduced=[r.concept for r in extraction.introduced],
                used=[r.concept for r in extraction.used],
                prerequisites=[p.model_dump(mode="json") for p in extraction.prerequisites],
                claims=extraction.claims,
                levels=levels,
                raw_load=state.load(extraction),
                loaded=[r.concept for r in refs],
                load=len(refs),
                ceiling=persona.load_ceiling,
                candidates=[s.rule_id for s in decision.candidates],
            )
        )
        decisions.append(decision)
        return decision

    args = [
        "check",
        str(source),
        "--lang",
        language,
        "--config",
        str(config),
        "--backend",
        "replay",
        "--fixtures",
        str(record),
        "--format",
        "json",
    ]

    def check():
        output = io.StringIO()
        with redirect_stdout(output):
            code = cli.main(args)
        assert code in (0, 1)
        return json.loads(output.getvalue())

    with patch.object(RuleDecider, "decide", capture):
        observed = check()
    assert observed == check()
    assert len(observed["texts"]) == 1 and rows
    for row, decision in zip(rows, decisions, strict=True):
        row.update(withdrawn=decision.withdrawn, signals=[s.rule_id for s in decision.signals])
    findings = [
        dict(
            rule=d["rule_id"],
            line=d["line"],
            sentence=d["metrics"].get("sentence"),
            readers=d["metrics"]["personas"],
            message=d["message"],
        )
        for d in observed["diagnostics"]
    ]
    return {"findings": findings, "trace": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--d9", type=Path, help="extracted #261 runtime bundle")
    group.add_argument("--transfer", type=Path, help="extracted #275 QA inputs")
    args = parser.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    results = {}
    if args.d9:
        root = args.d9
        for item in json.loads((root / "manifest.json").read_text()):
            key = item["id"]
            results[key] = replay(
                Path("corpus/ai-docs") / (key + ".md"),
                root / "records" / (key + ".json"),
                root / "configs" / (key + ".yaml"),
                item["language"],
            )
    else:
        root = args.transfer
        for item in json.loads((root / "manifest.json").read_text()).values():
            for config in item["configs"]:
                path = root / config
                lang = yaml.safe_load(path.read_text())["lang"]
                results[path.stem] = replay(
                    root / item["source"], root / item["record"], path, lang
                )
    print(json.dumps(results, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
