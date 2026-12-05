"""Run #314 hybrid reviewer blind experiment (Arms A, B, C, D) under a hard USD 1.00 cap."""

from __future__ import annotations

import hashlib
import json
import os
import random
import tarfile
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import openai
import yaml

from brainlint.backends import ReplayExtractor, ReplayFixture
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.llm import make_openai_extractor
from brainlint.rules.decider import RuleDecider
from brainlint.sources import make_source

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HELDOUT = HERE / "heldout.json"
BUNDLE = ROOT / "qa/reports/d9-evaluation/runtime.tar.gz"
CORPUS = ROOT / "corpus/ai-docs"

RATES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6-astra": (10.0, 1.0, 50.0),
}
HARD_CAP_USD = 1.00

PROMPT_BASE = {
    "en": (
        "You are reviewing this text for the specified reader. Identify the first location where "
        "the author should make an edit so this reader does not lose the thread, give the reason "
        "and a minimal edit. If no change is needed for this reader, abstain. Return the original "
        "1-based line number, reason, and minimal edit in English. Do not rewrite the passage. "
        "To abstain, return line 0 and empty strings."
    ),
    "ru": (
        "Вы рецензируете этот текст для указанного читателя. Укажите первое место, где автору "
        "стоит внести изменение, чтобы читатель не потерял нить, причину и минимальную правку. "
        "Если изменения не нужны для этого читателя, воздержитесь. Верните номер исходной строки "
        "(с 1), причину и действие по-русски. Не переписывайте отрывок. Для воздержания верните "
        "0 и пустые поля."
    ),
}

TRACE_NOTE = {
    "en": (
        " You are also given an automated Brainlint per-reader trace (findings, open questions, "
        "and unstated premises with source lines). The trace may be wrong or incomplete and may "
        "be ignored whenever the source text and reader profile warrant a different decision."
    ),
    "ru": (
        " Вам также передан автоматический след чтения Brainlint для этого читателя "
        "(предупреждения, открытые вопросы и пропущенные предпосылки с номерами строк). "
        "След может быть ошибочным или неполным — игнорируйте его, если исходный текст и "
        "профиль читателя требуют другого решения."
    ),
}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["line", "reason", "edit"],
    "properties": {
        "line": {"type": "integer"},
        "reason": {"type": "string"},
        "edit": {"type": "string"},
    },
}


class BudgetMeter:
    def __init__(self, ledger_path: Path, cap_usd: float = HARD_CAP_USD) -> None:
        self.path = ledger_path
        self.cap_usd = cap_usd
        self.client = openai.OpenAI(max_retries=2, timeout=90)
        self.responses = self
        self._lock = threading.Lock()
        self.rows: list[dict] = json.loads(self.path.read_text()) if self.path.exists() else []
        self._by_req: dict[str, dict] = {
            r["request"]: r for r in self.rows if r.get("status") == "complete"
        }

    def _save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.rows, ensure_ascii=False, indent=2) + "\n")
        tmp.replace(self.path)

    def total_usd(self) -> float:
        return sum(float(r.get("usd", 0.0)) for r in self.rows)

    def create(self, *, _tag: str = "cli", **params):
        model = params["model"]
        rate = RATES[model]
        params["store"] = False
        params.setdefault("service_tier", "default")
        if model == "gpt-6-astra":
            params.setdefault("max_output_tokens", 450)
        elif _tag != "cli":
            params.setdefault("max_output_tokens", 500)
        payload = json.dumps(params, sort_keys=True, ensure_ascii=False).encode()
        req_hash = hashlib.sha256(payload).hexdigest()
        max_out = params.get("max_output_tokens", 1200)
        reserve = ((len(payload) / 3.0 + 512) * rate[0] + max_out * rate[2]) / 1e6
        with self._lock:
            if req_hash in self._by_req and "output_text" in self._by_req[req_hash]:
                cached = self._by_req[req_hash]
                return _CachedResponse(cached["output_text"], cached.get("returned", model))
            if self.total_usd() + reserve > self.cap_usd:
                msg = f"Budget cap {self.cap_usd} exceeded ({self.total_usd():.4f} + {reserve:.4f})"
                raise RuntimeError(msg)
            row = {
                "tag": _tag,
                "model": model,
                "request": req_hash,
                "status": "pending",
                "usd": reserve,
            }
            self.rows.append(row)
            self._save()
        start = time.monotonic()
        try:
            res = self.client.responses.create(**params)
            u = res.usage
            inp = u.input_tokens or 0
            cached_inp = getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0
            out = u.output_tokens or 0
            usd = ((inp - cached_inp) * rate[0] + cached_inp * rate[1] + out * rate[2]) / 1e6
            with self._lock:
                row.update(
                    status="complete",
                    usd=round(usd, 7),
                    input=inp,
                    cached=cached_inp,
                    output=out,
                    seconds=round(time.monotonic() - start, 3),
                    returned=res.model,
                    output_text=res.output_text,
                )
                self._by_req[req_hash] = row
                self._save()
            return res
        except Exception as exc:
            with self._lock:
                row.update(
                    status="error",
                    error=type(exc).__name__,
                    seconds=round(time.monotonic() - start, 3),
                )
                self._save()
            raise


class _CachedResponse:
    def __init__(self, output_text: str, model: str) -> None:
        self.output_text = output_text
        self.model = model
        self.status = "completed"
        self.output = []
        self.usage = type(
            "U", (), {"input_tokens": 0, "output_tokens": 0, "input_tokens_details": None}
        )()


def extract_trace(result, reader_id: str) -> dict:
    """Build compact per-reader Brainlint trace (findings, open questions, unstated premises)."""
    findings = []
    for d in result.diagnostics:
        if reader_id in d.metrics.get("personas", []):
            sev = d.severity.value if hasattr(d.severity, "value") else str(d.severity)
            findings.append(
                {
                    "line": d.line,
                    "rule_id": d.rule_id,
                    "severity": sev,
                    "message": d.message,
                }
            )
    outcome = next(
        (o for o in result.analysis.reader_outcomes if o["reader"] == reader_id),
        {"open_questions": [], "history": []},
    )
    unstated = []
    for step in result.analysis.steps:
        line = result.source_text.count("\n", 0, step.sentence.span[0]) + 1
        for p in step.extraction.prerequisites:
            if not p.stated_in_text:
                unstated.append(
                    {
                        "line": line,
                        "sentence": step.sentence.id,
                        "concept": p.concept,
                        "proposition": p.proposition,
                        "given": p.given,
                        "target": p.target,
                    }
                )
    return {
        "findings": findings,
        "open_questions": outcome.get("open_questions", []),
        "unstated_premises": unstated,
    }


def cli_first_card(trace: dict) -> dict:
    if not trace["findings"]:
        return {"line": 0, "reason": "", "edit": ""}
    first = trace["findings"][0]
    return {
        "line": first["line"],
        "reason": f"{first['rule_id']}: {first['message']}",
        "edit": first["message"],
    }


def call_reviewer(
    meter: BudgetMeter,
    *,
    tag: str,
    model: str,
    lang: str,
    profile: dict,
    vocabulary: dict,
    source_text: str,
    trace: dict | None,
) -> dict:
    system = PROMPT_BASE[lang] + (TRACE_NOTE[lang] if trace is not None else "")
    payload = {
        "profile": {
            k: profile[k]
            for k in ("id", "stereotype", "goal", "overlay", "misconceptions")
            if k in profile
        },
        "vocabulary": vocabulary,
        "overlay_scale": "0 unknown, 1 recognized, 2 operational, 3 fluent",
        "source": list(enumerate(source_text.splitlines(), 1)),
    }
    if trace is not None:
        payload["brainlint_trace"] = trace
    started = time.monotonic()
    res = meter.create(
        _tag=tag,
        model=model,
        reasoning={"effort": "low"},
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "first_review",
                "strict": True,
                "schema": SCHEMA,
            }
        },
    )
    elapsed = round(time.monotonic() - started, 3)
    parsed = json.loads(res.output_text)
    return {"card": parsed, "seconds": elapsed, "model": res.model}


def run_heldout(meter: BudgetMeter, cache_root: Path) -> list[dict]:
    data = json.loads(HELDOUT.read_text())
    os.environ["BRAINLINT_CACHE"] = str(cache_root)
    readings = []
    for fam in data["families"]:
        for variant_name, text in fam["variants"].items():
            cfg = load_config(
                overrides={
                    "lang": fam["lang"],
                    "concepts": fam["concepts"],
                    "personas": fam["personas"],
                    "llm": {"backend": "openai"},
                }
            )
            t0 = time.monotonic()
            with patch("openai.OpenAI", return_value=meter):
                ext = make_openai_extractor(cfg.llm)
                res = lint(
                    make_source(f"{fam['id']}-{variant_name}.md", text, "markdown"),
                    cfg,
                    ext,
                    RuleDecider(cfg),
                )
            cli_seconds = round(time.monotonic() - t0, 3)
            cli_usd = float(res.summary["llm"].get("estimated_cost_usd") or 0.0)
            for persona in fam["personas"]:
                rid = f"{fam['id']}__{variant_name}__{persona['id']}"
                trace = extract_trace(res, persona["id"])
                readings.append(
                    {
                        "id": rid,
                        "split": "held_out",
                        "family": fam["id"],
                        "variant": variant_name,
                        "lang": fam["lang"],
                        "reader": persona["id"],
                        "profile": persona,
                        "vocabulary": fam["concepts"],
                        "source_text": text,
                        "trace": trace,
                        "arm_A": {
                            "card": cli_first_card(trace),
                            "seconds": cli_seconds,
                            "lint_usd": cli_usd,
                        },
                    }
                )
    return readings


def run_d9_traces() -> list[dict]:
    readings = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(BUNDLE, "r:gz") as tar:
            tar.extractall(root, filter="data")
        manifest = json.loads((root / "manifest.json").read_bytes())
        for row in manifest:
            name = row["id"]
            text = (CORPUS / f"{name}.md").read_text(encoding="utf-8")
            cfg_data = yaml.safe_load((root / f"configs/{name}.yaml").read_bytes())
            cfg_data["lang"] = row["language"]
            cfg_data["llm"] = {"backend": "replay", "fixtures": str(root / f"records/{name}.json")}
            cfg = load_config(overrides=cfg_data)
            t0 = time.monotonic()
            res = lint(
                make_source(f"corpus/ai-docs/{name}.md", text, "markdown"),
                cfg,
                ReplayExtractor(ReplayFixture.load(root / f"records/{name}.json")),
                RuleDecider(cfg),
            )
            cli_seconds = round(time.monotonic() - t0, 3)
            persona = cfg_data["personas"][0]
            trace = extract_trace(res, persona["id"])
            readings.append(
                {
                    "id": name,
                    "split": "d9",
                    "family": name,
                    "variant": "full_doc",
                    "lang": row["language"],
                    "reader": persona["id"],
                    "profile": persona,
                    "vocabulary": cfg_data.get("concepts", {}),
                    "source_text": text,
                    "trace": trace,
                    "arm_A": {
                        "card": cli_first_card(trace),
                        "seconds": cli_seconds,
                        "lint_usd": 0.0,
                    },
                }
            )
    return readings


def main() -> None:
    if not os.environ.get("OPENAI_API_KEY") or os.getenv("BRAINLINT_OFFLINE") == "1":
        raise RuntimeError("Live #314 run requires OPENAI_API_KEY and online mode")
    meter = BudgetMeter(HERE / "ledger.json", HARD_CAP_USD)
    cache_root = Path("/private/tmp/bl314-cache")
    cache_root.mkdir(parents=True, exist_ok=True)

    heldout = run_heldout(meter, cache_root)
    d9 = run_d9_traces()

    def eval_reading(r: dict) -> dict:
        out = {
            "id": r["id"],
            "split": r["split"],
            "family": r["family"],
            "variant": r["variant"],
            "lang": r["lang"],
            "reader": r["reader"],
            "trace_counts": {
                "findings": len(r["trace"]["findings"]),
                "open_questions": len(r["trace"]["open_questions"]),
                "unstated_premises": len(r["trace"]["unstated_premises"]),
            },
            "arms": {"A": r["arm_A"]},
        }
        for arm_id, model, use_trace in (
            ("B", "gpt-6-astra", False),
            ("C", "gpt-6-astra", True),
            ("D", "gpt-6-luna", True),
        ):
            try:
                res = call_reviewer(
                    meter,
                    tag=f"{r['split']}:{r['id']}:{arm_id}",
                    model=model,
                    lang=r["lang"],
                    profile=r["profile"],
                    vocabulary=r["vocabulary"],
                    source_text=r["source_text"],
                    trace=r["trace"] if use_trace else None,
                )
                out["arms"][arm_id] = res
            except Exception as exc:
                out["arms"][arm_id] = {
                    "card": {"line": 0, "reason": "", "edit": ""},
                    "error": f"{type(exc).__name__}: {exc}",
                    "seconds": 0.0,
                }
        return out

    # Run held-out first, then D9, with bounded parallelism.
    completed = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for res in pool.map(eval_reading, heldout):
            completed.append(res)
            print(f"DONE heldout {res['id']} spend=${meter.total_usd():.4f}", flush=True)
        for res in pool.map(eval_reading, d9):
            completed.append(res)
            print(f"DONE d9 {res['id']} spend=${meter.total_usd():.4f}", flush=True)

    (HERE / "results-raw.json").write_text(
        json.dumps(completed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Create deterministic randomized masked cards for blind scoring before unmasking.
    rng = random.Random(3142026)
    masked_cards = []
    mask_key = {}
    for row in completed:
        order = ["A", "B", "C", "D"]
        rng.shuffle(order)
        mask_key[row["id"]] = {f"card_{i}": arm for i, arm in enumerate(order, 1)}
        cards = {}
        for i, arm in enumerate(order, 1):
            cards[f"card_{i}"] = row["arms"][arm]["card"]
        masked_cards.append(
            {
                "id": row["id"],
                "split": row["split"],
                "lang": row["lang"],
                "reader": row["reader"],
                "cards": cards,
            }
        )
    (HERE / "masked-cards.json").write_text(
        json.dumps(masked_cards, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (HERE / "mask-key.json").write_text(
        json.dumps(mask_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"ALL DONE. Total live USD: ${meter.total_usd():.6f}")


if __name__ == "__main__":
    main()
