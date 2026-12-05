"""Replay frozen #278 samples from the repo root. Emits a per-variant CLI ledger."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
COUNTER = {
    "en": [
        "How do you clear the counter?",
        "To clear the counter, press the green button.",
        "To display the counter, press the blue button.",
        "The panel has three buttons.",
        "Why does the counter retain its value?",
        "Who may authorize erasure?",
        "When are the records archived?",
        "This concludes the inspection.",
    ],
    "ru": [
        "Как очистить счётчик?",
        "Чтобы очистить счётчик, нажмите зелёную кнопку.",
        "Чтобы показать счётчик, нажмите синюю кнопку.",
        "На панели три кнопки.",
        "Почему счётчик сохраняет значение?",
        "Кто разрешает удаление?",
        "Когда архивируют записи?",
        "На этом проверка завершена.",
    ],
}


def profile(lang, readme=False):
    goals = {
        "en": ("Clear the counter.", "Explain why the counter retains its value."),
        "ru": ("Очистить счётчик.", "Объяснить, почему счётчик сохраняет значение."),
    }[lang]
    label = "counter reset procedure" if lang == "en" else "способ очистки счётчика"
    if readme:
        goals = ("Run an offline review.", "Explain how offline review and cache selection work.")
        label = "commands for replay and offline cache selection"
    return {
        "lang": lang,
        "concepts": {"operation": label},
        "personas": [
            {
                "id": f"{role}_{prior}",
                "audience": "primary" if role == "act" and prior == 0 else "secondary",
                "stereotype": "reader" if lang == "en" else "читатель",
                "goal": goal,
                "overlay": {"operation": prior},
                "load_ceiling": 3,
                "informativeness_floor": 0,
            }
            for role, goal in zip(("act", "explain"), goals, strict=True)
            for prior in (0, 2)
        ],
    }


def question(text, qid):
    return {"text": text, "extraction": {"questions_opened": [{"id": qid, "text": text}]}}


def counter(lang, variant):
    how, answer, other, filler, why, who, when, end = COUNTER[lang]
    response = {"correct": answer, "unlinked": answer, "different": other, "absent": filler}[
        variant
    ]
    detail = {}
    if variant in {"correct", "unlinked"}:
        detail = {
            "role": "instruction",
            "used": [{"concept": "operation", "surface": "counter" if lang == "en" else "счётчик"}],
            "questions_closed": ["how"] if variant == "correct" else [],
        }
    rows = [
        question(how, "how"),
        {"text": response, "extraction": detail},
        question(why, "why"),
        question(who, "who"),
        question(when, "when"),
        {"text": end, "extraction": {}},
    ]
    return rows


def measure(src, fixture, cfg, lang):
    args = [
        sys.executable,
        "-m",
        "brainlint",
        "check",
        str(src),
        "--backend",
        "replay",
        "--lang",
        lang,
        "--fixtures",
        str(fixture),
        "--format",
        "json",
    ]
    if cfg:
        args.extend(["--config", str(cfg)])
    run = subprocess.run(
        args,
        env=dict(os.environ, BRAINLINT_OFFLINE="1"),
        capture_output=True,
        text=True,
        check=False,
    )
    if run.returncode not in (0, 1):
        raise RuntimeError(run.stderr or run.stdout)
    result = json.loads(run.stdout)
    summary = result["texts"][0]["summary"]
    qud = [
        {
            "rule": d["rule_id"],
            "line": d["line"],
            "readers": d["metrics"]["personas"],
            "message": d["message"],
        }
        for d in result["diagnostics"]
        if d["rule_id"] in ("QUD002", "QUD003")
    ]
    return {
        "n_diagnostics": len(result["diagnostics"]),
        "qud": qud,
        "open": {
            r["reader"]: [[q["line"], q["text"]] for q in r["open_questions"]]
            for r in summary["reader_outcomes"]
        },
    }


def main():
    readme = subprocess.check_output(["git", "show", "bec9a56:README.md"], text=True)
    ledger = {}
    with tempfile.TemporaryDirectory() as folder:
        src, fixture, cfg = [Path(folder) / n for n in ("source.md", "record.json", "config.yaml")]
        cfg.write_text(json.dumps(profile("en", readme=True)))
        for variant, command in [
            ("intact", None),
            ("help", "uv run brainlint --help"),
            ("empty", ""),
        ]:
            lines = readme.splitlines()
            if command is not None:
                for line in (60, 68):
                    lines[line - 1] = command
            src.write_text("\n".join(lines) + "\n")
            for name, personas in [("default", None), ("crossed", cfg)]:
                ledger[f"readme/{variant}/{name}"] = measure(
                    src, HERE / "readme-record.json", personas, "en"
                )
        for lang in COUNTER:
            cfg.write_text(json.dumps(profile(lang)))
            for variant in ["correct", "different", "absent", "unlinked"]:
                rows = counter(lang, variant)
                fixture.write_text(json.dumps({"extractions": rows}, ensure_ascii=False))
                series = []
                for n in range(1, len(rows) + 1):
                    src.write_text("\n\n".join(r["text"] for r in rows[:n]))
                    series.append(measure(src, fixture, cfg, lang))
                ledger[f"counter/{lang}/{variant}"] = series
        for case, panel in json.loads((HERE / "qa-panel.json").read_text()).items():
            src.write_text(panel["text"])
            fixture.write_text(json.dumps(panel["fixture"], ensure_ascii=False))
            for name, settings in panel["profiles"].items():
                cfg.write_text(json.dumps(settings, ensure_ascii=False))
                ledger[f"qa/{case}-{name}"] = measure(src, fixture, cfg, panel["lang"])
    print(json.dumps(ledger, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
