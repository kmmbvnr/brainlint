"""Recompute the paper's cell counts without running acquisition."""

import json
from collections import Counter

from run import HERE, load_inputs, verdict

inputs = load_inputs()
labels = json.loads((HERE.parent / "public-pilot/key.json").read_bytes())
manual = json.loads((HERE / "manual.json").read_bytes())
responses = {
    e["key"]: json.loads(e["text"])
    for e in map(json.loads, (HERE / "responses.jsonl").read_text().splitlines())
    if e["event"] == "response"
}
assert inputs.keys() == labels.keys() == manual.keys() == responses.keys()
for name, observations in (("automatic", responses), ("manual", manual)):
    for arm in ("direct", "structured"):
        totals = Counter()
        for key, source in inputs.items():
            result = verdict(source, observations[key])[arm]
            closed = result == "answered" if arm == "direct" else result
            totals[source["lang"], "true" if labels[key]["closed"] else "wrong"] += int(closed)
        print(name, arm, dict(sorted(totals.items())))
