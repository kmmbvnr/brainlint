import json

import pytest
from compare440 import ARMS, Audit, Ledger, cases, pipeline

from brainlint.sources import make_source
from brainlint.splitter import split_source
from tests.test_reader_decider import FakeLunaClient, _preds


def test_lines():
    for c in cases():
        _, sentences = split_source(make_source("text.txt", "\n".join(c["lines"]), "txt"))
        assert [s.text for s in sentences] == c["lines"]


@pytest.mark.parametrize("arm", ARMS[:5])
def test_visible(arm, tmp_path, monkeypatch):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "local"))
    c = next(cases())

    def response(req):
        s = json.loads(req["input"][1]["content"])["current_sentence"]
        return dict(
            rule="LOD002",
            quote=s,
            reason="missing premise",
            edit="please supply",
            taught_terms=[],
            addressed_misconceptions=[],
        )

    client = FakeLunaClient(
        decisions_fn=lambda body: _preds({q["name"]: 0.99 for q in body["questions"]}, body),
        stage2_fn=response,
    )
    create = client.create

    def with_usage(**request):
        res = create(**request)
        res.usage.model_dump = lambda: dict(input_tokens=300, output_tokens=60)
        return res

    client.create = with_usage
    meter = Audit(client, Ledger(tmp_path / "cost"), "test", c, arm)
    result = pipeline(meter, c, arm, tmp_path)
    assert len(meter.inputs) == 12
    assert result["incremental"] == [["LOD002"]] * 4
    monkeypatch.setenv("BRAINLINT_OFFLINE", "1")
    assert pipeline(None, c, arm, tmp_path, result["recording"]) == result
