"""Render a measured arm's accepted edit and repair events in source order."""

import argparse
import json
from pathlib import Path


def advice(trace, lang):
    edits = []
    for row in trace:
        for event in row["accepted"]:
            line = event["line"]
            if event["kind"] == "blocked":
                edits.append(
                    dict(
                        line=line,
                        reason=event["text"],
                        target=event["quote"],
                        message=event["edit"],
                    )
                )
            elif event["kind"] == "repair":
                earlier = event["earlier"]
                message = (
                    f"Перенесите пояснение из строки {line} перед выводом в строке {earlier}."
                    if lang == "ru"
                    else f"Move line {line} before the conclusion at line {earlier}."
                )
                edits.append(
                    dict(line=line, earlier=earlier, target=event["quote"], message=message)
                )
    return edits


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trace", type=Path)
    parser.add_argument("case")
    parser.add_argument("arm", choices=("prefix", "feedback"))
    args = parser.parse_args()
    lang = json.loads(Path(__file__).with_name("inputs.json").read_text())[args.case]["lang"]
    for item in advice(json.loads(args.trace.read_text())[args.case][args.arm], lang):
        print(f"{item['line']}: {item['message']}")
