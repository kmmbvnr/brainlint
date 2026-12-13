import json
from types import SimpleNamespace

from compare_cuts import CAP, Ledger, Meter, direct, jobs, shipped
from cuts_panel import cases
from key import key

from tests.test_reader_decider import FakeLunaClient, _preds


def test_matrix():
    assert len(key()) == 32
    assert len({j[0] for j in jobs()}) == 1530
    for c in cases():
        assert len(c["lines"]) == len(key()[c["case"]])


def test_cli_offline(monkeypatch, tmp_path):
    monkeypatch.delenv("BRAINLINT_OFFLINE", raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "cache"))
    c = next(cases())
    sdk = FakeLunaClient(decisions_fn=lambda b: _preds({}, b), stage2_fn=lambda _: None)
    client = Meter(sdk, Ledger(tmp_path / "cost", CAP), "fake")
    a = shipped(client, c, "advice", 0, tmp_path)
    assert not a["cuts"] and a["recording"]["goal_responses"]

    class Fake:
        def __init__(self):
            self.responses = self

        def create(self, **kwargs):
            payload = dict(safe=False, blocking_sentence_id="s1", kind="needed_fact", reason="test")
            usage = dict(input_tokens=100, output_tokens=20, input_tokens_details={})
            return SimpleNamespace(
                output_text=json.dumps(payload),
                usage=SimpleNamespace(**usage, model_dump=lambda: usage),
            )

    client = Meter(Fake(), Ledger(tmp_path / "cost", CAP), "fake")
    assert not shipped(client, c, "isolated", 1, tmp_path)["safe"]
    assert not direct(client, c, "isolated", 1, "gpt-6-astra")["safe"]
    a = shipped(client, c, "shorten", 0, tmp_path)
    assert a["text"] == "\n".join(c["lines"])
    assert len(client.calls) == 3 + 2 * len(c["lines"])
