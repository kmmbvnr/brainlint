"""Retain zero-usage quota refusals separately. Never replace a generated answer."""

import sys

from priority422 import RAW, load


def refusal(d):
    return (
        not d["model"]
        and d["usd"] == 0
        and d["error"]
        and "limit" in d["output"]
        and "resets" in d["output"]
        and not d["usage"]["input_tokens"]
        and not d["usage"]["output_tokens"]
    )


if __name__ == "__main__":
    for p in RAW.glob("*.json"):
        if p.name.startswith("refusal-"):
            continue
        d = load(p)
        if isinstance(d, dict) and "usd" in d and refusal(d):
            dest = RAW / f"refusal-{int(sys.argv[1])}-{p.name}"
            assert not dest.exists()
            p.rename(dest)
