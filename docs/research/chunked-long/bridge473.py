"""Study-only MCP stdio transport for chunk473. No file tools exposed to readers."""

import json
import sys
from pathlib import Path

import chunk473


def handle(method, p):
    if method == "initialize":
        return dict(
            protocolVersion=p["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo=dict(name="brainlint", version="1"),
        )
    if method == "tools/list":
        return dict(
            tools=[
                dict(
                    name="brainlint",
                    description=(
                        "Run brainlint start or answer. For answer supply reply as a JSON array "
                        "of finding objects (or [] for none)."
                    ),
                    inputSchema=dict(
                        type="object",
                        properties=dict(
                            command=dict(type="string", enum=["start", "answer"]),
                            reply=dict(type="array", items=dict(type="object")),
                        ),
                        required=["command"],
                    ),
                )
            ]
        )
    if method != "tools/call":
        return {}
    state = Path("reading.json")
    s = json.loads(state.read_text(encoding="utf-8"))
    a = p["arguments"]
    try:
        if a["command"] == "answer":
            chunk473.answer(s, a.get("reply"))
            state.write_text(chunk473.encode(s), encoding="utf-8")
        if chunk473.done(s):
            out = "Done. All chunks are saved. End this session now."
        else:
            out = chunk473.prompt(s)
    except ValueError as err:
        out = "Correct and retry. " + str(err)
    with open("trace", "a", encoding="utf-8") as log:
        print(chunk473.encode([a, out]), file=log)
    return dict(content=[dict(type="text", text=out)])


if __name__ == "__main__":
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" in msg:
            print(
                chunk473.encode(
                    dict(
                        jsonrpc="2.0",
                        id=msg["id"],
                        result=handle(msg["method"], msg.get("params", {})),
                    )
                ),
                flush=True,
            )
