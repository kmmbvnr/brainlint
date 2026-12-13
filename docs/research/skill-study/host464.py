"""Study host. Only explicit --live runs call the API."""

import json
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from cli464 import production
from docs464 import HERE, cases, digest, encode, numbered

# isort: split
from meter import Ledger, Meter

CAP = 25_000_000
MODEL = "gpt-6-luna"
RAW = HERE / "raw"
SKILL = (HERE / "brainlint-study/SKILL.md").read_text()
INTRO, REST = SKILL.split("## Reader")
READ, REST = REST.split("## Checker")
CHECK = REST.split("## Host")[0]
STR = {"type": "string"}
INT = {"type": "integer"}
RULES = ["LOD002", "LOD003", "MIS001", "REF001", "RED001"]
FIELDS = dict(line=INT, quote=STR, rule=dict(type="string", enum=RULES), reason=STR, edit=STR)
CHECKS = dict(index=INT, action=dict(type="string", enum=["keep", "ask", "drop"]), question=STR)


def schema(fields):
    item = dict(type="object", additionalProperties=False, required=list(fields), properties=fields)
    return dict(
        type="object",
        additionalProperties=False,
        required=["items"],
        properties=dict(items=dict(type="array", items=item)),
    )


def verify():
    for line in (HERE / "run.sha256").read_text().splitlines():
        h, p = line.split(maxsplit=1)
        if digest((HERE / p).read_text()) != h:
            raise ValueError(p)


def jobs():
    for c in cases():
        for a in "ABCD":
            for k in range(3):
                yield f"{c['case']}-{a}-{k}", c, a, k


def host(c, a, ask):
    n = len(c["lines"])
    proposals = []
    invalid = []
    start = 1
    for end in [n // 3, 2 * n // 3, n] if a == "D" else [n]:
        payload = dict(reader=c["reader"], text=numbered(c, end), start=start, end=end)
        prompt = INTRO + READ
        if a == "B":
            prompt += (
                "\nSelf-check using these rules before returning final findings only.\n" + CHECK
            )
        for f in ask(prompt, payload, FIELDS):
            i = f["line"]
            if not (
                start <= i <= end
                and f["quote"].strip()
                and f["quote"] in c["lines"][i - 1]
                and f["reason"].strip()
                and f["edit"].strip()
            ):
                invalid.append(f)
            else:
                proposals.append(f)
        start = end + 1
    if a == "B":
        return dict(findings=proposals, invalid=invalid)
    payload = dict(reader=c["reader"], text=numbered(c), proposals=list(enumerate(proposals, 1)))
    decisions = ask(
        INTRO + CHECK + "\nReturn each supplied one-based index once. Fill question only for ask.",
        payload,
        CHECKS,
    )
    by_id = {d["index"]: d for d in decisions}
    if len(by_id) != len(decisions) or set(by_id) != set(range(1, len(proposals) + 1)):
        raise ValueError("incomplete verification")
    result = []
    for i, f in enumerate(proposals, 1):
        d = by_id[i]
        if d["action"] == "ask":
            assert d["question"].strip()
            result.append(dict(f, edit=d["question"]))
        elif d["action"] == "keep":
            result.append(f)
    return dict(findings=result, before=proposals, decisions=decisions, invalid=invalid)


def request(client, log, prompt, payload, fields):
    args = dict(
        model=MODEL,
        store=False,
        reasoning={"effort": "low"},
        max_output_tokens=5000,
        input=[dict(role="system", content=prompt), dict(role="user", content=encode(payload))],
        text=dict(
            format=dict(type="json_schema", name="result", strict=True, schema=schema(fields))
        ),
    )
    r = client.responses.create(**args)
    log.append(dict(request=args, output=r.output_text, model=r.model))
    return json.loads(r.output_text)["items"]


def worker(job):
    import openai

    name, c, a, _ = job
    ledger = Ledger(RAW / "cost.sqlite", CAP)
    with openai.OpenAI(timeout=120, max_retries=0) as sdk, tempfile.TemporaryDirectory() as tmp:
        client = Meter(sdk, ledger, name)
        start = time.monotonic()
        log = []
        if a == "A":
            row = production(client, c, Path(tmp))
        else:
            row = host(c, a, lambda *args: request(client, log, *args))
        row.update(log=log, calls=client.calls, seconds=time.monotonic() - start)
        with (RAW / f"{name}.json").open("x") as out:
            out.write(encode(row))
        return name, len(row["findings"]), ledger.total()


if __name__ == "__main__":
    verify()
    if sys.argv[1:] == ["--live"]:
        Ledger(RAW / "cost.sqlite", CAP)
        todo = [j for j in jobs() if not (RAW / f"{j[0]}.json").exists()]
        random.Random(464).shuffle(todo)
        with ProcessPoolExecutor(20) as pool:
            for f in as_completed([pool.submit(worker, j) for j in todo]):
                print(*f.result(), flush=True)
