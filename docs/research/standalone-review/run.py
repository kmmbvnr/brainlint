"""One paired review of frozen private inputs. The manifest maps case to text/config paths."""

import argparse
import hashlib
import json
import os
import time
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import openai
import yaml

from brainlint.cli import main as check

PROMPT = """Вы рецензируете этот короткий текст для указанного читателя. Укажите первое место,
где автору стоит внести изменение, причину и минимальную правку. Если изменения не нужны,
воздержитесь. Верните номер исходной строки, причину и действие по-русски. Не переписывайте
отрывок. Для воздержания верните 0 и пустые поля."""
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
RATES = {"gpt-6-luna": (0.1, 0.01, 0.5), "gpt-6-astra": (10, 1, 50)}


def write(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


class Meter:
    def __init__(self, directory):
        self.responses = self
        self.client = openai.OpenAI(max_retries=0, timeout=90)
        self.path = directory / "ledger.json"
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else []
        self.case = ""

    def create(self, **params):
        model = params["model"]
        rate = RATES[model]
        params["service_tier"] = "default"
        params["max_output_tokens"] = 650 if model == "gpt-6-astra" else 1400
        payload = json.dumps(params, sort_keys=True, ensure_ascii=False).encode()
        reserve = ((len(payload) + 1024) * rate[0] + params["max_output_tokens"] * rate[2]) / 1e6
        if sum(r["usd"] for r in self.rows) + reserve > 0.50:
            raise ValueError("aggregate cap")
        row = dict(
            case=self.case, model=model, request=hashlib.sha256(payload).hexdigest(), usd=reserve
        )
        self.rows.append(row)
        write(self.path, self.rows)
        start = time.monotonic()
        res = self.client.responses.create(**params)
        u = res.usage
        i, c, o = u.input_tokens, u.input_tokens_details.cached_tokens, u.output_tokens
        row.update(
            usd=((i - c) * rate[0] + c * rate[1] + o * rate[2]) / 1e6,
            input=i,
            cached=c,
            output=o,
            seconds=time.monotonic() - start,
            returned=res.model,
            status=res.status,
        )
        write(self.path, self.rows)
        return res


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if not os.environ.get("OPENAI_API_KEY") or os.getenv("BRAINLINT_OFFLINE") == "1":
        raise ValueError("live study requires authorized credentials")
    out = args.directory
    out.mkdir(exist_ok=True)
    os.environ["BRAINLINT_CACHE"] = str(out / "cache")
    meter = Meter(out)
    for key, pair in json.loads(args.manifest.read_text()).items():
        text, config = Path(pair["text"]), Path(pair["config"])
        settings = yaml.safe_load(config.read_text())
        meter.case = key
        for arm in pair["order"]:
            native = out / f"{key}-{arm}.json"
            if native.exists():
                continue
            # A failed attempt remains in the denominator on restart.
            write(native, dict(status="unavailable"))
            started = time.monotonic()
            try:
                if arm == "brainlint":
                    stdout = StringIO()
                    with patch("openai.OpenAI", return_value=meter), redirect_stdout(stdout):
                        rc = check(
                            [
                                "check",
                                str(text),
                                "--config",
                                str(config),
                                "--backend",
                                "openai",
                                "--record",
                                str(out / f"{key}-record.json"),
                                "--format",
                                "json",
                            ]
                        )
                    if rc not in (0, 1):
                        raise ValueError(f"CLI exit {rc}")
                    response = json.loads(stdout.getvalue())
                else:
                    payload = {
                        "profile": settings["personas"][0],
                        "vocabulary": settings.get("concepts", {}),
                        "overlay_scale": "0 unknown, 1 recognized, 2 operational, 3 fluent",
                        "source": list(enumerate(text.read_text().splitlines(), 1)),
                    }
                    res = meter.create(
                        model="gpt-6-astra",
                        reasoning={"effort": "low"},
                        store=False,
                        input=[
                            {"role": "system", "content": PROMPT},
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
                    response = {"raw": res.output_text, "status": res.status}
                write(
                    native,
                    dict(status="complete", seconds=time.monotonic() - started, response=response),
                )
            except Exception as exc:
                write(
                    native,
                    dict(
                        status="unavailable",
                        error=type(exc).__name__,
                        seconds=time.monotonic() - started,
                    ),
                )
        print(key, flush=True)


if __name__ == "__main__":
    main()
