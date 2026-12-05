"""Source-preserving and lossy supplied claim controls for the closed-note test."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from replay import compare

TEXT = {
    "en": (
        "In hall A, the cart goes from north to south on weekdays.",
        "In hall B, the cart goes from north to south on weekdays.",
        "In hall A, the cart goes from south to north on weekdays.",
        "In hall A, the cart does not run on Fridays.",
        "Which route and days apply in each hall?",
    ),
    "ru": (
        "В зале А тележка едет с севера на юг по будням.",
        "В зале Б тележка едет с севера на юг по будням.",
        "В зале А тележка едет с юга на север по будням.",
        "В зале А тележка не ходит по пятницам.",
        "Какой маршрут и расписание действуют в каждом зале?",
    ),
}


def controls(work):
    results = {}
    for lang, (base, owner, direction, exception, task) in TEXT.items():
        cfg = work / "config.yaml"
        cfg.write_text(
            yaml.safe_dump(
                {
                    "lang": lang,
                    "personas": [
                        {
                            "id": "target",
                            "stereotype": "clerk",
                            "load_ceiling": 3,
                            "informativeness_floor": 0,
                        }
                    ],
                }
            )
        )
        for label, last in [
            ("repeat", base),
            ("owner", owner),
            ("direction", direction),
            ("exception", exception),
        ]:
            sentences = [base, *([base] * 4), last, task]
            text = work / "case.md"
            text.write_text(
                base + "\n\n## Notes\n\n" + "\n\n".join(sentences[1:6]) + "\n\n## Task\n\n" + task
            )
            for encoding in ["faithful", "collapsed"]:
                rows = [
                    {
                        "text": s,
                        "extraction": {
                            "role": "claim",
                            "claims": [base if encoding == "collapsed" and i == 5 else s],
                        },
                    }
                    for i, s in enumerate(sentences)
                ]
                record = work / "case.json"
                record.write_text(json.dumps({"extractions": rows}, ensure_ascii=False))
                results[f"{lang}-{label}-{encoding}"] = compare(text, record, cfg, lang, work)[
                    "claims"
                ]
    return results


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        values = controls(Path(tmp))
    Path(sys.argv[1]).write_text(json.dumps(values, ensure_ascii=False, sort_keys=True) + "\n")
