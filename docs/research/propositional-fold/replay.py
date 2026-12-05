"""Run floor 0, floor 1 and an exact prior-claim gate. Save the edited reading copies."""

import argparse
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from brainlint import cli, linter
from brainlint.rules.decider import RuleDecider


def edited(text, findings, label):
    ranges = sorted(
        {
            (d["start"], d["end"])
            for d in findings
            if d["metrics"].get("variant") == "window" and d["rule_id"] == "RED001"
        }
    )
    merged = []
    for start, end in ranges:
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    markup = visible = text
    for start, end in reversed(merged):
        summary = f"<summary>{label}</summary>"
        markup = (
            markup[:start] + f"<details>{summary}\n\n{text[start:end]}\n\n</details>" + markup[end:]
        )
        visible = visible[:start] + label + visible[end:]
    return markup, visible


def reading(source, config, record, lang, gated):
    text = source.read_text()
    args = [
        "check",
        str(source),
        "--lang",
        lang,
        "--config",
        str(config),
        "--backend",
        "replay",
        "--fixtures",
        str(record),
    ]
    history = {}
    decisions = []
    original = RuleDecider.decide
    finish = linter.finalize

    def before(decider, s, e, p, state):
        history[s.id, p.id] = state.claims.copy()
        return original(decider, s, e, p, state)

    def finalize(steps, settings, decider):
        finish(steps, settings, decider)
        hidden = set()
        for i, step in enumerate(steps):
            for reader in step.personas:
                for signal in list(reader.decision.signals):
                    if signal.rule_id != "RED001" or signal.variant != "window":
                        continue
                    a, b = signal.span
                    block = [s for s in steps[i:] if a <= s.sentence.span[0] < b]
                    prior = history[step.sentence.id, reader.persona_id]
                    witnesses = {
                        claim: s.sentence.id
                        for s in steps[:i]
                        if s.sentence.id not in hidden
                        for claim in s.extraction.claims
                        if claim in prior
                    }
                    missing = [
                        dict(
                            sentence=s.sentence.id,
                            claims=[c for c in s.extraction.claims if c not in witnesses],
                        )
                        for s in block
                        if not s.extraction.claims
                        or any(c not in witnesses for c in s.extraction.claims)
                    ]
                    established = {
                        c: witnesses[c]
                        for s in block
                        for c in s.extraction.claims
                        if c in witnesses
                    }
                    decisions.append(
                        dict(
                            reader=reader.persona_id,
                            span=[a, b],
                            missing=missing,
                            witnesses=established,
                        )
                    )
                    if gated and missing:
                        reader.decision.signals.remove(signal)
                    else:
                        hidden.update(s.sentence.id for s in block)

    def invoke(flags):
        buf = io.StringIO()
        with redirect_stdout(buf):
            status = cli.main([*args, *flags])
        assert status in (0, 1)
        return buf.getvalue()

    ordinary = json.loads(invoke(["--format", "json"]))
    with patch.object(RuleDecider, "decide", before), patch.object(linter, "finalize", finalize):
        output = json.loads(invoke(["--format", "json"]))
        audit = decisions.copy()
        plain = invoke([])
    assert len(output["texts"]) == 1
    if not gated:
        assert output == ordinary
    findings = [{k: v for k, v in d.items() if k != "path"} for d in output["diagnostics"]]
    markup, visible = edited(text, findings, "Note" if lang == "en" else "Примечание")
    return dict(
        plain=plain.replace(str(source), source.name),
        findings=findings,
        audit=audit,
        markup=markup,
        visible=visible,
    )


def compare(source, record, config, lang, work):
    settings = yaml.safe_load(config.read_bytes())
    output = {}
    for arm, floor in [("floor0", 0), ("floor1", 1), ("claims", 1)]:
        for reader in settings["personas"]:
            reader["informativeness_floor"] = floor
        active = work / "active.yaml"
        active.write_text(yaml.safe_dump(settings, allow_unicode=True))
        output[arm] = reading(source, active, record, lang, arm == "claims")
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--edited", type=Path)
    args = p.parse_args()
    os.environ["BRAINLINT_OFFLINE"] = "1"
    root = args.folder
    manifest = json.loads((root / "manifest.json").read_bytes())
    results = {}
    with TemporaryDirectory() as scratch:
        files = []
        if isinstance(manifest, list):
            for item in manifest:
                n = item["id"]
                files.append(
                    (
                        n,
                        Path("corpus/ai-docs") / (n + ".md"),
                        root / "records" / (n + ".json"),
                        root / "configs" / (n + ".yaml"),
                        item["language"],
                    )
                )
            for lang, n in [("en", "event-loop"), ("ru", "hash-table")]:
                path = Path("examples") / lang
                files.append(
                    (
                        n,
                        path / (n + ".md"),
                        path / "fixtures" / (n + ".json"),
                        path / "brainlint.yaml",
                        lang,
                    )
                )
        else:
            for n, item in manifest.items():
                cfg = root / item["configs"][0]
                settings = yaml.safe_load(cfg.read_bytes())
                lang = item.get("lang") or settings["lang"]
                files.append((n, root / item["source"], root / item["record"], cfg, lang))
        for n, source, record, config, lang in files:
            results[n] = compare(source, record, config, lang, Path(scratch))
            if isinstance(manifest, list):
                results[n]["configured"] = reading(source, config, record, lang, False)
            if args.edited:
                args.edited.mkdir(parents=True, exist_ok=True)
                for arm, r in results[n].items():
                    (args.edited / f"{n}-{arm}.md").write_text(r["markup"])
                    (args.edited / f"{n}-{arm}-closed.txt").write_text(r["visible"])
    args.output.write_text(json.dumps(results, ensure_ascii=False, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
