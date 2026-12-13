"""Check fixed evidence/diagnosis pairs and metering offline."""

import json
import sys
from itertools import chain
from unittest.mock import patch

from repair451 import CAP, CONTRACTS, HERE, detect, digest, encode, frozen, prompt, repairs, verify

# isort: split
from replay_matched import check_cost

sys.path.insert(0, str(HERE.parent / "balanced-cuts"))
from cuts_archive import restore, write


def jobs(folder):
    return chain(detect(), repairs(folder))


def check(folder):
    verify()
    assert frozen(folder) == (HERE / "locations.sha256").read_text()
    amount = calls = n = 0
    for name, c, a, _, extra in jobs(folder):
        r = json.loads((folder / f"{name}.json").read_text())
        n += 1
        amount += check_cost("cli" if a in CONTRACTS else a, r["calls"])
        calls += len(r["calls"])
        if extra and not r.get("error"):
            _, source, f = extra
            assert r["request"] == digest(encode(prompt(c, f, source, a)))
            (new,) = r["findings"]
            assert dict(new, edit=f["edit"]) == f
    assert amount <= CAP / 1e6
    return n, calls, amount


if __name__ == "__main__":
    path = HERE / "observations.jsonl.gz"
    folder = HERE / "raw"
    with patch("cuts_archive.jobs", lambda: jobs(folder)):
        if sys.argv[1:] == ["--pack"]:
            print(check(folder))
            write(folder, path)
        else:
            restore(path, folder)
            print(check(folder))
