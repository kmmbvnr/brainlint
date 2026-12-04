"""Paired component interventions on immutable sentence extractions for #226."""

import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.models import ConceptState, Mastery, Prerequisite
from brainlint.procedure import ProcedureHistory
from brainlint.reader import advance
from brainlint.report import format_reader_summary, format_text
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source
from scripts.measurement_extraction import Calls, NoCache

BASE = Path(__file__).resolve().parents[1] / "docs/research"
DATA = BASE / "example-ablation"
HASH = "d7a1830b1517082661a41e2497177c0923fc5fa912ad7739e961c0b5c1816a50"
BLIND = ("shipped", "remove", "demand")
ORACLE = ("acquisition", "prerequisite", "both", "repair")
ALIASES = {
    "число_промежутков": "gap_count",
    "запас_разделителей": "divider_stock",
    "чистая_длительность": "net_duration",
    "запас_плёнки": "tape_stock",
}


def config(c):
    target = next(iter(c["concepts"]))
    return load_config(
        overrides={
            "lang": c["lang"],
            "concepts": {k: {"label": v} for k, v in c["concepts"].items()},
            "personas": [
                {
                    "id": r,
                    "stereotype": p,
                    "overlay": {target: 0 if r == "novice" else 2},
                    "goal": c.get("goal", ""),
                    "audience": "primary" if r == "novice" else "secondary",
                    "load_ceiling": 3,
                    "informativeness_floor": 0,
                }
                for r, p in c["priors"].items()
            ],
        }
    )


def freeze(live):
    path = DATA / "inputs.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != HASH:
        raise ValueError("Unapproved fresh control")
    calls = Calls(live, directory=DATA, budget=0.035, max_calls=48)
    recordings = {}
    for k, c in json.loads(path.read_text()).items():
        cfg = config(c)
        model = make_openai_extractor(cfg.llm, client=calls)
        model.cache = NoCache()
        model.offline_only = False
        rows = []
        extract = model.extract

        def capture(sentence, context, extract=extract, rows=rows):
            e = extract(sentence, context)
            rows.append({"text": sentence.text, "extraction": e.model_dump(mode="json")})
            return e

        with patch.object(model, "extract", capture):
            lint(make_source(k, c["text"], "text"), cfg, model, RuleDecider(cfg))
        recordings[k] = rows
    return recordings


def norm(s):
    return s.strip(" .").casefold()


def run_arm(k, c, rows, arm, gold, summaries=False):
    cfg = config(c)
    source = make_source(k, c["text"], "text")
    replay = ReplayExtractor(ReplayFixture(extractions=rows))
    extract = replay.extract
    observe = ProcedureHistory.observe
    trace = []
    # Oracle-only skill learned outside a production example is kept in this
    # ledger and exposed at each subsequent decision. The normal learned-summary
    # renderer indexes example-role rows; it cannot represent such provenance.
    ledger = {}
    saved = {}
    from brainlint.reader import prepare

    def apply_ledger(state, extraction, now, number, memory):
        shadow = ledger.get(id(state), {})
        saved[id(state)] = {}
        for cid, sentence in shadow.items():
            item = state.concepts.setdefault(cid, ConceptState(level=Mastery.UNKNOWN))
            saved[id(state)][cid] = (item.level, item.operational_at)
            item.level, item.operational_at = Mastery.OPERATIONAL, sentence
        prepare(state, extraction, now, number, memory)

    def extract_step(sentence, context):
        e = extract(sentence, context)
        line = source.text.count("\n", 0, sentence.span[0]) + 1
        if arm == "demand":
            claims = {norm(x) for x in context.claims}
            pro = [
                p.model_copy(update={"stated_in_text": True})
                if p.proposition.strip() and norm(p.proposition) in claims
                else p
                for p in e.prerequisites
            ]
            e = e.model_copy(update={"prerequisites": pro})
        if arm in ("prerequisite", "both", "repair") and line == c["task_line"]:
            pro = (
                [
                    Prerequisite(
                        concept=gold["target"], proposition=gold["reason"], stated_in_text=False
                    )
                ]
                if gold["target"]
                else []
            )
            e = e.model_copy(update={"prerequisites": pro})
        return e

    def transition(state, persona, sentence, e, end_time, number):
        line = source.text.count("\n", 0, sentence.span[0]) + 1
        entry = {cid: int(state.level(cid)) for cid in c["concepts"]}
        for cid, (level, stamp) in saved.get(id(state), {}).items():
            state.concepts[cid].level, state.concepts[cid].operational_at = level, stamp
        old = {
            cid: (
                state.level(cid),
                state.concepts[cid].operational_at if cid in state.concepts else None,
            )
            for cid in e.concept_ids()
        }
        advance(state, persona, sentence, e, end_time, number)
        if arm in ("remove", "demand", "acquisition", "both", "repair") and e.role == "example":
            defined = {r.concept for r in e.introduced}
            for cid, (level, stamp) in old.items():
                state.concepts[cid].level = max(level, Mastery.HEARD_OF if cid in defined else 0)
                state.concepts[cid].operational_at = stamp
        if arm in ("acquisition", "both", "repair") and line == gold["worked_line"]:
            cid = gold["worked"]
            if cid and state.level(cid) < 2:
                ledger.setdefault(id(state), {})[cid] = sentence
        trace.append(
            {
                "reader": persona.id,
                "line": line,
                "entry": entry,
                "after": {
                    cid: (2 if cid in ledger.get(id(state), {}) else int(state.level(cid)))
                    for cid in c["concepts"]
                },
                "prerequisites": [
                    (p.concept, p.proposition, p.stated_in_text) for p in e.prerequisites
                ],
            }
        )

    def match(history, sentence, e, state, index, text, previous):
        line = index.position(sentence.span[0])[0]
        if arm == "repair" and line == gold["repair_line"]:
            # Match this one pending original premise; leave every other claim
            # and prerequisite untouched for the normal observer/decider.
            key = norm(gold["reason"])
            gap = history.pending.get(key)
            if gap and gap["line"] == c["task_line"]:
                a, b = sentence.span
                history.events.append(
                    dict(
                        kind="repair",
                        earlier=gap["sentence"],
                        premise=gap["premise"],
                        text=gap["premise"],
                        source=sentence.text,
                        sentence=sentence.id,
                        section=sentence.section,
                        start=a,
                        end=b,
                        line=line,
                    )
                )
                del history.pending[key]
        observe(history, sentence, e, state, index, text, previous)

    with (
        patch.object(replay, "extract", extract_step),
        patch("brainlint.pipeline.prepare", apply_ledger),
        patch("brainlint.pipeline.advance", transition),
        patch.object(ProcedureHistory, "observe", match),
    ):
        result = lint(source, cfg, replay, RuleDecider(cfg))
    return {
        **({"reader_summary": format_reader_summary([result], detailed=True)} if summaries else {}),
        "rendered": format_text([result]),
        "diagnostics": [
            [d.rule_id, d.line, d.column, d.message, d.metrics.get("personas", [])]
            for d in result.diagnostics
        ],
        "trace": trace,
        "history": {
            o["reader"]: [e for e in o["history"] if e["kind"] in ("repair", "gap", "connection")]
            for o in result.analysis.reader_outcomes
        },
    }


def diagnosis():
    cases, records, gold = {}, {}, {}
    old = BASE / "comprehension-audit"
    for c in json.loads((old / "cases.json").read_text()):
        cid = c["id"]
        for kind in ("absent", "incidental", "worked", "late"):
            k = f"{cid}-{kind}"
            rows = json.loads((old / f"{k}.json").read_text())["extractions"]
            parts = [r["text"] for r in rows]
            task = 1 + 2 * parts.index(c["task"])
            reason = (
                "Divide the input speed by the input-to-output rotation ratio."
                if cid == "gear_ratio"
                else c["premise"]
            )
            cases[k] = dict(
                text="\n\n".join(parts),
                concepts={cid: c["label"]},
                lang="en",
                task_line=task,
                priors={"novice": "novice", "experienced": "experienced"},
            )
            records[k] = rows
            gold[k] = dict(
                target=cid,
                reason=reason,
                worked=cid if kind == "worked" else None,
                worked_line=task - 2 if kind == "worked" else None,
                repair_line=task + 2 if kind == "late" and cid == "round_up" else None,
            )
    old = BASE / "worked-concepts"
    traces = json.loads((old / "trace.json").read_text())
    for k, c in json.loads((old / "inputs.json").read_text()).items():
        cs = {ALIASES.get(cid, cid): label for cid, label in c["watch_vocabulary"].items()}
        target = ALIASES.get(c["task_target"], c["task_target"])
        worked = k in ("M2", "M4", "M5")
        parts = c["text"].split("\n\n")
        cases[k] = dict(c, concepts=cs, task_line=3)
        records[k] = [
            dict(text=t, extraction=e) for t, e in zip(parts, traces[k]["steps"], strict=True)
        ]
        gold[k] = dict(
            target=target,
            reason=parts[-1],
            worked=target if worked else None,
            worked_line=1 if worked else None,
            repair_line=None if worked else 5,
        )
    return cases, records, gold


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--summaries", action="store_true")
    p.add_argument("--mode", choices=["record", "blind", "oracle", "diagnosis"], default="blind")
    a = p.parse_args()
    if a.mode == "record":
        out = freeze(a.live)
    else:
        cases = json.loads((DATA / "inputs.json").read_text())
        records = json.loads((DATA / "recordings.json").read_text())
        gold = json.loads((DATA / "annotations.json").read_text()) if a.mode == "oracle" else {}
        if a.mode == "diagnosis":
            cases, records, gold = diagnosis()
        arms = BLIND if a.mode == "blind" else ORACLE if a.mode == "oracle" else BLIND + ORACLE
        out = {
            k: {arm: run_arm(k, c, records[k], arm, gold.get(k, {}), a.summaries) for arm in arms}
            for k, c in cases.items()
        }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
