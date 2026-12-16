"""Produce masked review records and a separate lookup from a trial directory."""

import json
import random
import sys
from pathlib import Path

root = Path(sys.argv[1])
jobs = json.loads((root / "order.json").read_text())
random.Random(1481).shuffle(jobs)
lookup = {}
records = []
for index, (case, revision, repeat) in enumerate(jobs):
    path = root / f"{case}-{revision}-{repeat}"
    if not (path / "status").exists():
        continue
    key = f"{case}-{index:02}"
    lookup[key] = path.name
    record = {"id": key, "status": (path / "status").read_text(), "events": []}
    agents = set()
    completed = set()
    for line in (path / "events").read_text().splitlines():
        event = json.loads(line)
        if event["type"] != "item.completed":
            continue
        item = event["item"]
        kind = item["type"]
        if kind == "agent_message":
            record["events"].append([item.get("phase"), item["text"]])
        elif kind == "collab_tool_call":
            if item["tool"] == "spawn_agent" and item["status"] == "completed":
                agents.update(item["receiver_thread_ids"])
            for agent, state in item["agents_states"].items():
                if state["status"] == "completed":
                    completed.add(agent)
            record["events"].append([item["tool"], item["status"]])
        else:
            record["events"].append([kind, item.get("status")])
    record["spawned"] = len(agents)
    record["completed"] = len(agents & completed)
    if (path / "after").exists():
        record["after"] = (path / "after").read_text()
    records.append(record)
(root / "masked.jsonl").write_text(
    "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records)
)
(root / "lookup.json").write_text(json.dumps(lookup, indent=2))
print(len(records), "of", len(jobs))
