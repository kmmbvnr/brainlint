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


def test_unresolved_cut_has_no_credit():
    from cut_scores import measure

    c = next(cases())
    r = measure(
        dict(
            c=c,
            task="advice",
            labels="SPU",
            data=dict(
                seconds=0, calls=[], cuts=[dict(line=2), dict(line=1), dict(line=1), dict(line=3)]
            ),
            codes=[["NNNNY", "YYYYN", "YYYYN", "YUYNN"], ["NNNNY", "YYYYN", "YYYYN", "YYNNY"]],
        )
    )
    assert (r["useful"], r["other"], r["harm"], r["unknown"]) == (1, 1, 1, 1)
    assert r["cut_P"] == r["cut_U"] == r["cut_S"] == 1
    assert r["dissent_harm"] == 1 and r["first_rank"] == 2 and r["prior_harm"] == 1


def test_purpose_is_independent_of_answers():
    from cut_scores import measure

    c = next(cases())
    data = dict(seconds=0, calls=[], text="\n".join(c["lines"][2:]))
    entry = dict(c=c, task="shorten", labels="PSPPPPPS", data=data, codes=["YYNYYY"] * 2)
    r = measure(entry)
    assert r["in_range"] and not r["success"]
    assert r["lost_purpose_despite_answers"] == r["harm_Y"] == 1
    entry["codes"] = ["YYYYYN"] * 2
    assert measure(entry)["success"]
    data["text"] = ""
    r = measure(entry)
    assert r["empty"] and not r["success"] and not r["possible"]


def test_no_protection_by_missing_label():
    import pytest
    from cut_scores import paired
    from masks import validate

    with pytest.raises(ValueError):
        validate({}, {"abc": {}})
    assert not paired({"en": [1, 1, 1], "ru": [1, 1, 1]})["minimum_met"]


def test_hidden_data():
    from masks import item

    c = next(cases())
    row = dict(cuts=[dict(line=2, reason="repeat")], calls=[], seconds=1)
    seen = item(c, "advice", row)
    assert set(seen) == {"reader", "lines", "advice"}
    assert set(seen["advice"][0]) == {"line", "reason", "edit"}
    assert item(c, "isolated", row) is None
    assert "answers" not in item(c, "shorten", dict(text="revision"))


def test_invalid_rewrite_is_a_failure_without_a_length():
    from cut_scores import measure
    from cuts_tables import reductions

    c = next(cases())
    entry = dict(
        c=c,
        k=0,
        arm="gpt-6-luna",
        task="shorten",
        codes=[],
        labels="PSPPPPPS",
        data=dict(error="malformed", seconds=1, calls=[dict(upper_usd=0.001)]),
    )
    r = measure(entry)
    assert r["invalid"] and not r["success"] and not r["possible"]
    assert r["usd"] == 0.001 and "reduction" not in r
    assert reductions([entry])[c["case"], 0]["gpt-6-luna"] is None


def test_offline_publication(tmp_path, capsys):
    import cut_scores
    from compare_cuts import HERE
    from cuts_archive import check, restore
    from cuts_tables import render

    folder = tmp_path / "raw"
    restore(HERE / "observations.jsonl.gz", folder)
    requests, usd = check(folder)
    assert requests == 3567 and round(usd, 6) == 4.338585
    assert len(list(folder.glob("*.json"))) == 1530
    rows = list(cut_scores.load(folder))
    assert len([e for e in rows if e["data"].get("error")]) == 3
    render(folder)
    assert capsys.readouterr().out == (HERE / "tables.md").read_text()
    scores = cut_scores.summarize(rows)
    assert scores["advice|cli|visible"] == dict(eligible=9, focal=0, either=0)
    assert scores["advice|cli|later"] == dict(eligible=24, focal=0, either=0)
    assert scores["advice|gpt-6-astra|later"]["either"] == 24
    assert scores["advice|gpt-6-luna|later"]["either"] == 23
    assert scores["either|gpt-6-astra|paired0"]["wins"] == 6
    assert scores["unrestricted|gpt-6-astra|paired0"]["sign_p"] == 1
    for arm in cut_scores.ARMS:
        second = scores[f"advice|{arm}|second"]
        assert second == dict(S=15, P=18, cut_S=0 if arm == "cli" else 15, cut_P=0)
