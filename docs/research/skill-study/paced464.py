"""Resume unchanged Qwen ballots after explicit HTTP rate limits."""

import json
import os
import sys
import time

import judge464
import openai
from host464 import CAP, RAW, Ledger, encode, verify
from judge464 import SEEDS, judge, packs, valid

ORIGINAL = judge464.PROMPT
RECOVER = """
Every applied and why string MUST contain text. Even if the edit is rejected,
write what it would change in applied. For a deletion name the deleted text.
For a question write the request. Never leave applied empty."""


def rejected(ledger, name, status=429):
    with ledger.connect() as db:
        db.execute("begin immediate")
        key, held = db.execute(
            "select rowid,held from calls where job=? and status='failed'", (name,)
        ).fetchone()
        db.execute("update calls set status='reserved_error',cost=held where rowid=?", (key,))
    with (RAW / "rejections.jsonl").open("a") as out:
        print(encode(dict(job=name, status=status, reserved=held)), file=out)


def main():
    verify()
    ledger = Ledger(RAW / "cost.sqlite", CAP)
    seed = SEEDS[1]
    with openai.OpenAI(
        api_key=os.environ["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1",
        max_retries=0,
        timeout=120,
    ) as client:
        for i, payload in enumerate(packs(RAW, seed)):
            for attempt in range(6):
                judge464.PROMPT = ORIGINAL + (RECOVER if attempt >= 3 else "")
                name = f"vote-{seed}-{i}-{attempt}"
                path = RAW / f"{name}.json"
                if not path.exists():
                    for tries in range(4):
                        start = time.monotonic()
                        try:
                            result = judge(client, name, payload, seed, ledger)
                            break
                        except (openai.RateLimitError, openai.APITimeoutError) as exc:
                            rejected(
                                ledger,
                                name,
                                429 if isinstance(exc, openai.RateLimitError) else "timeout",
                            )
                            if tries == 3:
                                raise
                            time.sleep(65)
                    result.update(seconds=time.monotonic() - start)
                    path.write_text(encode(result))
                    print(name, ledger.total(), flush=True)
                    time.sleep(min(65, 1 + result["calls"][0]["output"] * 0.061))
                try:
                    valid(json.loads(path.read_text())["raw"], payload)
                    break
                except (ValueError, KeyError, AssertionError, TypeError):
                    continue
            else:
                raise ValueError(name)


if __name__ == "__main__":
    assert sys.argv[1:] == ["--live"]
    main()
