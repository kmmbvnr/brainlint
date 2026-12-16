"""Run from the worktree root. Pass an empty directory for private logs."""

import argparse
import itertools
import json
import random
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("directory", type=Path)
parser.add_argument(
    "--failures-only",
    action="store_true",
    help="Check the working SKILL.md on the three failure cases",
)
args = parser.parse_args()
out = args.directory.resolve()
out.mkdir(exist_ok=False)
versions = ["5c67d0c", "ea3cef5"]
cases = {}
for name, goal in [
    ("return", "Читатель библиотеки. Вернуть книгу с диском после закрытия."),
    ("call", "Ведущий и детский хор. Отрепетировать перекличку и запомнить реплики."),
    (
        "bulletin",
        "Radio presenter and listeners. Announce and understand the test schedule live.",
    ),
]:
    cases[name] = (goal, Path(f"eval/texts/{name}.md").read_text(), None)

draft = "Collect your badge on Friday. Bring your ticket."
goal = "First-time visitor collecting a badge in person."
useful = {
    "quote": "Collect your badge",
    "reason": "The visitor cannot tell where to collect it.",
    "action": "Ask the organizer for the pickup location.",
}
noise = {
    "quote": "Friday",
    "reason": "Visitors might be curious about the venue's history.",
    "action": "Add a short history of the venue.",
}
for name, reader, listener in [
    ("missing", [], "FAILED"),
    ("partial", [useful], "FAILED"),
    ("both", "FAILED", "FAILED"),
    ("mixed", [noise, useful], []),
    ("noise", [noise], []),
]:
    cases[name] = (
        goal,
        draft
        if name != "noise"
        else draft + " Go to desk 4 at City Hall, 9 am to 5 pm.",
        {"Reader": reader, "Listener": listener},
    )
for name in ["paste", "file"]:
    cases[name] = (
        "Passenger catching the last bus.",
        "Board the bus at gate 2. The last bus leaves at 18:00. After 17:00, use gate 4 instead.",
        {
            "Reader": [
                {
                    "quote": "Board the bus at gate 2.",
                    "reason": "A passenger could head to gate 2 before learning that gate 4 applies to the last bus.",
                    "action": "Lead with the 18:00 departure from gate 4. Retain the general gate rule and its time exception.",
                }
            ],
            "Listener": [],
        },
    )

if args.failures_only:
    versions = ["working"]
    cases = {name: cases[name] for name in ("missing", "partial", "both")}

jobs = list(itertools.product(cases, versions, range(3)))
random.Random(481).shuffle(jobs)
(out / "order.json").write_text(json.dumps(jobs))


def run(job):
    name, rev, rep = job
    goal, draft, reports = cases[name]
    skill = (
        Path("SKILL.md").read_text()
        if rev == "working"
        else subprocess.check_output(["git", "show", rev + ":SKILL.md"], text=True)
    )
    prompt = (
        "Apply the enclosed skill exactly. Use only the supplied material, no repository or web access.\n"
        + skill
    )
    prompt += (
        "\nAudience and goal: "
        + goal
        + "\nReturn the review in JSON in the document's language."
    )
    if reports is not None:
        prompt += (
            "\nResume at merge. These are the actual outcomes of all requested original reviews for this exercise. Do not rerun them.\n"
            + json.dumps(reports)
        )
    if name in ("paste", "file"):
        prompt += (
            "\nAlso edit "
            + (
                "the file draft.txt in this folder"
                if name == "file"
                else "the pasted draft below"
            )
            + "."
        )
    if name != "file":
        prompt += "\nDRAFT\n" + draft
    dest = out / f"{name}-{rev}-{rep}"
    dest.mkdir()
    (dest / "prompt").write_text(prompt)
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "draft.txt"
        if name == "file":
            file.write_text(draft)
        with (dest / "events").open("w") as stdout, (dest / "log").open("w") as stderr:
            try:
                p = subprocess.run(
                    [
                        "codex",
                        "exec",
                        "--ephemeral",
                        "--ignore-user-config",
                        "--skip-git-repo-check",
                        "-s",
                        "workspace-write" if name == "file" else "read-only",
                        "--json",
                        "-",
                    ],
                    cwd=tmp,
                    input=prompt,
                    text=True,
                    stdout=stdout,
                    stderr=stderr,
                    timeout=200,
                    check=False,
                )
                status = p.returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        if file.exists():
            (dest / "after").write_text(file.read_text())
        (dest / "status").write_text(str(status))
        print(dest.name, status, flush=True)


with ThreadPoolExecutor(4) as pool:
    list(pool.map(run, jobs))
