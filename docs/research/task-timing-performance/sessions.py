"""Execute two prospectively specified task stages using ChatGPT-authenticated Codex."""

import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

READER = """Use no tools. Read as the person described. Carry out the requested task using only
the visible passage and your stated prior. You may abstain if a justified choice is impossible.
Distinguish a provisional guess from a supported choice. Give the choice or abstention, its
reason, and exact source line(s) and quotation supporting your answer. Answer in the passage's
language. Keep it brief."""
EDITOR = """Use no tools. Review this passage for its stated reader. Below are two independent
model task attempts: at the decision line and with the complete passage. What, if anything,
should the author edit first? Consider what the text asks the reader to do and when. Give one
action or no change, its reason, the line requiring it, and the exact source line that provides
the needed information if one exists. Distinguish a missing rule from a later rule that actually
applies. Use the passage language. Keep it brief."""


def render(row, lines):
    return row["prior"] + "\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(lines, 1))


def execute(job):
    path, prompt = job
    if path.exists():
        raise ValueError(f"Refusing to overwrite frozen response {path}")
    with TemporaryDirectory() as tmp:
        env = {k: v for k, v in os.environ.items() if k not in {"OPENAI_API_KEY", "CODEX_API_KEY"}}
        cmd = [
            "codex",
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--skip-git-repo-check",
            "-C",
            tmp,
            "-s",
            "read-only",
            "-m",
            "gpt-6.2-sol",
            "--json",
            "-o",
            str(path),
            "-",
        ]
        result = subprocess.run(cmd, input=prompt, text=True, capture_output=True, env=env)
        result.check_returncode()
        events = [json.loads(line) for line in result.stdout.splitlines()]
        if any(
            event.get("item", {}).get("type") not in {None, "agent_message", "reasoning"}
            for event in events
        ):
            raise ValueError(f"Unexpected tool event in {path}")
        if not path.read_text().strip():
            raise ValueError(f"Empty response in {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("reader", "editor"))
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    jobs = []
    for name, row in json.loads(args.inputs.read_text()).items():
        full = row["passage"]
        prefix = full[: row["decision_line"]]
        if args.stage == "reader":
            for phase, visible in [("decision", prefix), ("later", full)]:
                jobs.append(
                    (
                        out / f"{name}-{phase}.txt",
                        READER + "\n" + render(row, visible) + "\n" + row["question"],
                    )
                )
        else:
            answers = [(out / f"{name}-{phase}.txt").read_text() for phase in ("decision", "later")]
            prompt = (
                EDITOR
                + "\n"
                + render(row, full)
                + "\n"
                + row["question"]
                + f"\nDecision line {row['decision_line']}"
                + f"\nAt decision: {answers[0]}\nFull: {answers[1]}"
            )
            jobs.append((out / f"{name}-edit.txt", prompt))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(execute, jobs))
