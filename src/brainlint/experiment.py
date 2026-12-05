"""Find explicit evaluation evidence in an extraction without inferring a verdict."""

from dataclasses import dataclass, field


@dataclass
class ExperimentState:
    events: list[dict] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)
    pending_method: list[dict] = field(default_factory=list)

    def observe(self, sentence, extraction, reader, line, heading):
        text = sentence.text
        observation = extraction.experiment
        if not observation or not observation.quote.strip() or observation.quote not in text:
            return
        kind = observation.stage
        new_aim = kind == "evaluation"
        if new_aim:
            # Start a new episode; history retains events under their original aim.
            self.evidence.clear()
            self.pending_method.clear()
        elif not self.evidence:
            return
        item = {
            "text": observation.quote,
            "source": text,
            "sentence": sentence.id,
            "start": sentence.span[0],
            "end": sentence.span[1],
            "line": line,
            "prior_levels": {cid: int(reader.level(cid)) for cid in extraction.concept_ids()},
        }
        if not new_aim:
            item["evaluation_at"] = self.evidence["evaluation"][0]["sentence"]
        if kind in ("observations", "limits"):
            item["methods_read"] = [m["sentence"] for m in self.evidence.get("method", [])]
            if not item["methods_read"]:
                self.pending_method.append(item)
        self.evidence.setdefault(kind, []).append(item)
        self.events.append({"kind": kind, **item})
        if kind == "method" and self.pending_method:
            # Later methods add context, without retroactively claiming the earlier
            # outcome was supported when first read.
            self.events.append(
                {
                    **item,
                    "kind": "later_method_context",
                    "earlier": [e["sentence"] for e in self.pending_method],
                }
            )
            self.pending_method.clear()

    def compact(self):
        if not self.evidence.get("method") or not (
            self.evidence.get("observations") or self.evidence.get("limits")
        ):
            return {}
        return {
            "evaluation": self.evidence["evaluation"][:1],
            "method": self.evidence["method"][:2],
            "observations": self.evidence.get("observations", [])[:2],
            "limits": self.evidence.get("limits", [])[:2],
        }
