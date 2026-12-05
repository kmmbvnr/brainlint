"""Use the same CLI, extraction recording, source and config for both offline arms."""

import contextlib
import io
import json
import os
from unittest.mock import patch

from overlay import QUD, reader_finalize

from brainlint.cli import main


def measure(source, fixture, config, lang, relations=None, *, full=False):
    stream = io.StringIO()
    ledger = {}
    postpass = (
        contextlib.nullcontext()
        if relations is None
        else patch("brainlint.linter.finalize", reader_finalize(relations, ledger))
    )
    args = [
        "check",
        str(source),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
        "--config",
        str(config),
        "--lang",
        lang,
        "--format",
        "json",
    ]
    with (
        patch.dict(os.environ, BRAINLINT_OFFLINE="1"),
        postpass,
        contextlib.redirect_stdout(stream),
    ):
        code = main(args)
    if code not in (0, 1):
        raise ValueError(stream.getvalue())
    result = json.loads(stream.getvalue())
    findings = [
        {
            "line": d["line"],
            "rule": d["rule_id"],
            "readers": d["metrics"]["personas"],
            "message": d["message"],
        }
        for d in result["diagnostics"]
        if full or d["rule_id"] in QUD
    ]
    author = {
        p["reader"]: p["open_questions"] for p in result["texts"][0]["summary"]["reader_outcomes"]
    }
    return {"author": author, "advice": findings, "personal_history": ledger}
