"""Study-only MCP transport. No file tools are exposed to readers."""

import json
import sys
from pathlib import Path

import guide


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
                        "Run brainlint start or answer. For answer supply reply as a JSON array."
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
    s = json.loads(state.read_text())
    a = p["arguments"]
    try:
        if a["command"] == "answer":
            guide.answer(s, a.get("reply"))
            state.write_text(guide.encode(s))
        if guide.phase(s) != sys.argv[1]:
            out = (
                "Done. This pass is saved. End this session. The host starts the next fresh agent."
            )
        else:
            out = guide.prompt(s)
    except ValueError as err:
        out = "Correct and retry. " + str(err)
    with open("trace", "a") as log:
        print(guide.encode([a, out]), file=log)
    return dict(content=[dict(type="text", text=out)])


if __name__ == "__main__":
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" in msg:
            print(
                guide.encode(
                    dict(
                        jsonrpc="2.0",
                        id=msg["id"],
                        result=handle(msg["method"], msg.get("params", {})),
                    )
                ),
                flush=True,
            )
