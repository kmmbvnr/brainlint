"""Replay #249 privately sourced inputs with a single changed stage at a time.

Use PYTHONPATH=src for integrated main, or a directory containing the published
wheel for release. Inputs are the local #246 artifacts and independent QA fixtures.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import patch

import brainlint.pipeline as pipeline
from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.models import ConceptState, Mastery, Prerequisite
from brainlint.report import format_text
from brainlint.rules.decider import RuleDecider
from brainlint.sources import read_source

# Hand checks from the previously frozen #246 independent preregistration.
# line, earlier source line, baseline concept used as prior proxy, relation.
ORACLE = {
    "gas": [
        (
            4,
            3,
            "new:gravity",
            "Разность сил давления на равные площади должна уравновесить вес слоя.",
        ),
        (
            5,
            4,
            "pressure",
            "При постоянной температуре давление идеального газа "
            "пропорционально числу молекул в единице объёма.",
        ),
    ],
    "orbit": [
        (4, 2, "area", "За равные времена радиус от звезды заметает равные площади."),
        (
            5,
            4,
            "orbit",
            "Возле концов большой оси площадь короткого сектора приближённо "
            "равна половине произведения радиуса на длину дуги.",
        ),
    ],
    "waves": [
        (
            5,
            2,
            "new:emitter",
            "При равных полученных амплитудах в фазе амплитуда вчетверо больше, "
            "а интенсивность пропорциональна квадрату амплитуды.",
        ),
    ],
    "screw": [
        (
            4,
            2,
            "new:screw_jack",
            "Без трения при равномерном подъёме работа силы на ручке равна весу "
            "груза, умноженному на высоту подъёма.",
        ),
        (
            5,
            2,
            "new:screw_jack",
            "При прежнем шаге винта и вдвое меньшем пути ручки та же работа "
            "требует вдвое большей силы.",
        ),
    ],
}


def cases(originals, transfer):
    for cfg in sorted((originals / "private").glob("*.yaml")):
        name, _ = cfg.stem.split("-")
        yield cfg.stem, originals / "input" / (name + ".txt"), cfg, cfg.with_suffix(".record.json")
    for cfg in sorted(transfer.glob("*.yaml")):
        yield cfg.stem, cfg.with_suffix(".txt"), cfg, cfg.with_suffix(".json")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(key, src, cfg, fixture, arm, observations):
    config = load_config(str(cfg))
    data = ReplayFixture.load(fixture)
    source = read_source(str(src))
    trace = []
    original = key.split("-")[0]
    hand = {line: (given, cid, prop) for line, given, cid, prop in ORACLE.get(original, [])}
    raw = ReplayExtractor(data)
    advance = pipeline.advance

    prepare = pipeline.prepare

    def prepare_with_oracle_prior(state, extraction, *args):
        if arm in ("prior", "both") and state.persona_id == "graduate":
            for p in extraction.prerequisites:
                if p.concept.startswith("new:relation_"):
                    state.concepts.setdefault(p.concept, ConceptState(level=Mastery.OPERATIONAL))
        prepare(state, extraction, *args)

    def tracked_advance(state, *args):
        advance(state, *args)
        trace[-1]["after"] = {k: int(v.level) for k, v in state.concepts.items()}

    class Extract:
        def extract(self, sentence, ctx):
            e = raw.extract(sentence, ctx)
            n = len(ctx.read_so_far) + 1
            trace.append(
                dict(
                    line=n,
                    sentence=sentence.id,
                    role=e.role.value,
                    raw_prerequisites=[p.model_dump() for p in e.prerequisites],
                )
            )
            if arm == "candidate":
                result = observations[key][n - 1]
                if result["status"] == "unavailable":
                    return e
                pres = [p for p in e.prerequisites if p.stated_in_text]
                if result["status"] == "missing":
                    pres.append(
                        Prerequisite(
                            concept="new:inference_" + sentence.id,
                            target=result["target"],
                            given=result["given"],
                            proposition=result["relation"],
                            stated_in_text=False,
                        )
                    )
                return e.model_copy(update={"prerequisites": pres})
            # Supplemental ablation for the graduate's actual first false alert:
            # remove only the unsupported inference at the setup instruction.
            if arm == "setup_oracle" and key == "waves-graduate" and n == 2:
                return e.model_copy(update={"prerequisites": []})
            if n not in hand or arm in ("baseline", "setup_oracle"):
                return e
            given, cid, prop = hand[n]
            if arm in ("extraction", "both"):
                pres = [
                    Prerequisite(
                        concept=cid,
                        given=ctx.read_so_far[given - 1].text,
                        target=sentence.text,
                        proposition=prop,
                        stated_in_text=False,
                    )
                ]
            else:
                pres = e.prerequisites
            if arm in ("prior", "both"):
                # Isolate the binding, independent of the quality of the proposition.
                # Graduate knows this particular relation in the hand check.
                pres = [
                    p.model_copy(
                        update={
                            "concept": "new:relation_" + sentence.id,
                        }
                    )
                    for p in pres
                ]
            return e.model_copy(update={"prerequisites": pres})

    class TracedDecider(RuleDecider):
        def decide(self, sentence, extraction, persona, state):
            row = trace[-1]
            row["before"] = {k: int(v.level) for k, v in state.concepts.items()}
            row["given_to_decider"] = [
                p.model_dump()
                | {"type": type(p).__name__, "prior_level": int(p.prior_level(state))}
                for p in extraction.prerequisites
            ]
            decision = super().decide(sentence, extraction, persona, state)
            row["candidate_rules"] = [s.rule_id for s in decision.candidates]
            row["local_decision"] = [s.rule_id for s in decision.signals]
            return decision

    with (
        patch.object(pipeline, "advance", tracked_advance),
        patch.object(pipeline, "prepare", prepare_with_oracle_prior),
    ):
        result = lint(source, config, Extract(), TracedDecider(config))
    return dict(
        trace=trace,
        diagnostics=[d.to_dict() for d in result.diagnostics],
        report=format_text([result]),
        fixture_sha256=sha(fixture.read_bytes()),
        raw_observations=[
            dict(
                line=i,
                version=r.prompt_version,
                recorded_raw=r.raw is not None,
                sha256=sha(json.dumps(r.raw, ensure_ascii=False, sort_keys=True).encode())
                if r.raw
                else None,
            )
            for i, r in enumerate(data.extractions, 1)
        ],
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--originals", type=Path, default=Path("/private/tmp/bl246"))
    parser.add_argument("--transfer", type=Path, default=Path("/private/tmp/qa249/public"))
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--setup-oracle", action="store_true")
    args = parser.parse_args()
    assert not os.getenv("OPENAI_API_KEY")
    obs = json.loads(args.observations.read_text()) if args.observations else {}
    output = {}
    for key, src, cfg, fixture in cases(args.originals, args.transfer):
        arms = ["baseline"]
        if not args.baseline_only and key.split("-")[0] in ORACLE:
            arms += ["extraction", "prior", "both"]
        if args.setup_oracle and key == "waves-graduate":
            arms.append("setup_oracle")
        if obs:
            arms.append("candidate")
        output[key] = {arm: run(key, src, cfg, fixture, arm, obs) for arm in arms}
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
