#!/usr/bin/env python3
"""Generate the AI-written document corpus for issue #7 (corpus/ai-docs/).

Twelve documents: eight "explain this repository to a new reviewer" guides (Airlint and
brainlint, English and Russian, three models) and four tutorial explanations (two per language).
Inputs are read with ``git show <sha>:<path>`` so every input in the manifest is pinned to a
commit. The manifest records model, date, full prompt, input files with SHA, language, usage and
cost. Recorded text is scanned for key-like strings before anything is written.

Usage::

    uv run python scripts/generate_ai_docs.py         # dry run: plan, sizes, worst-case cost
    uv run python scripts/generate_ai_docs.py --live  # needs OPENAI_API_KEY in the environment

The budget guard stops before any call whose worst case would push the total over $2.00.
Standard-tier prices come from the official model pages on 2026-12-04 (see
docs/research/openai-apis.md).
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AIRLINT = Path(os.environ.get("AIRLINT_REPO", ROOT.parent.parent.parent / "11-airlint"))
OUT = ROOT / "corpus" / "ai-docs"
API = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
MAX_USD = 2.00
MAX_OUTPUT_TOKENS = 8000

# Strong / mid / small. USD per 1M tokens, Standard tier, prompts under 272K tokens.
MODELS = {
    "gpt-6.2-astra": {"input": 8.00, "output": 40.00, "effort": "low"},  # rejects "none"
    "gpt-6.1-terra": {"input": 1.00, "output": 5.00, "effort": "none"},
    "gpt-6-luna": {"input": 0.10, "output": 0.50, "effort": "none"},
}

REVIEWER_TASK = {
    "en": "Create a document that explains this repository to a new reviewer.",
    "ru": "Создай документ, который объясняет этот репозиторий новому ревьюеру.",
}
FORMAT_NOTE = {
    "en": "Write it in English, in Markdown.",
    "ru": "Пиши по-русски, в формате Markdown.",
}

REPOS = {
    "airlint": {
        "path": AIRLINT,
        "files": ["README.md", "docs/guide.md"],
        "package": "src/airlint",
        "url": "https://github.com/kmmbvnr/airlint",
    },
    "brainlint": {
        "path": ROOT,
        "files": ["README.md", "docs/CONCEPT.md"],
        "package": "src/brainlint",
        "url": "https://github.com/kmmbvnr/brainlint",
    },
}

DOCS = [
    # Reviewer guides: one repo x language with all three models, so model size is the only
    # difference; plus one cross-cell each.
    {"id": "airlint-reviewer-en-astra", "repo": "airlint", "lang": "en", "model": "gpt-6.2-astra"},
    {"id": "airlint-reviewer-en-terra", "repo": "airlint", "lang": "en", "model": "gpt-6.1-terra"},
    {"id": "airlint-reviewer-en-luna", "repo": "airlint", "lang": "en", "model": "gpt-6-luna"},
    {"id": "airlint-reviewer-ru-luna", "repo": "airlint", "lang": "ru", "model": "gpt-6-luna"},
    {
        "id": "brainlint-reviewer-ru-astra",
        "repo": "brainlint",
        "lang": "ru",
        "model": "gpt-6.2-astra",
    },
    {
        "id": "brainlint-reviewer-ru-terra",
        "repo": "brainlint",
        "lang": "ru",
        "model": "gpt-6.1-terra",
    },
    {"id": "brainlint-reviewer-ru-luna", "repo": "brainlint", "lang": "ru", "model": "gpt-6-luna"},
    {
        "id": "brainlint-reviewer-en-terra",
        "repo": "brainlint",
        "lang": "en",
        "model": "gpt-6.1-terra",
    },
    # Tutorials: no repository input.
    {
        "id": "tutorial-event-loop-en-terra",
        "lang": "en",
        "model": "gpt-6.1-terra",
        "prompt": "Explain the event loop to a Python developer who has never used async.",
    },
    {
        "id": "tutorial-db-index-en-luna",
        "lang": "en",
        "model": "gpt-6-luna",
        "prompt": "Explain database indexes to a front-end developer who has only used an ORM.",
    },
    {
        "id": "tutorial-git-rebase-ru-astra",
        "lang": "ru",
        "model": "gpt-6.2-astra",
        "prompt": "Объясни, что такое git rebase, разработчику, который всегда пользовался "
        "только merge.",
    },
    {
        "id": "tutorial-tls-handshake-ru-luna",
        "lang": "ru",
        "model": "gpt-6-luna",
        "prompt": "Объясни, как устроено TLS-рукопожатие, веб-разработчику, который знает "
        "HTTP, но не криптографию.",
    },
]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def repo_inputs(name: str) -> tuple[str, str, list[str]]:
    """Context text, commit SHA and input paths for one repository, read at a fixed commit."""
    spec = REPOS[name]
    repo = spec["path"]
    sha = git(repo, "rev-parse", "origin/main").strip()
    tree = [p for p in git(repo, "ls-tree", "-r", "--name-only", sha).splitlines()]
    parts = [f"Repository: {spec['url']} (commit {sha})", "", "## File tree", ""]
    parts += [p for p in tree if not p.startswith("corpus/")]
    used = list(spec["files"])
    for path in spec["files"]:
        parts += ["", f"## {path}", "", git(repo, "show", f"{sha}:{path}")]
    parts += ["", f"## Module docstrings ({spec['package']})", ""]
    for path in tree:
        if path.startswith(spec["package"] + "/") and path.endswith(".py"):
            try:
                doc = ast.get_docstring(ast.parse(git(repo, "show", f"{sha}:{path}")))
            except SyntaxError:
                doc = None
            if doc:
                parts += [f"### {path}", "", doc, ""]
                used.append(path)
    return "\n".join(parts), sha, used


def build(doc: dict, cache: dict) -> dict:
    lang = doc["lang"]
    if "repo" in doc:
        if doc["repo"] not in cache:
            cache[doc["repo"]] = repo_inputs(doc["repo"])
        context, sha, files = cache[doc["repo"]]
        task = f"{REVIEWER_TASK[lang]} {FORMAT_NOTE[lang]}"
        user = f"{task}\n\n{context}"
        inputs = {"repository": REPOS[doc["repo"]]["url"], "commit": sha, "files": files}
        kind = "reviewer-guide"
    else:
        task = f"{doc['prompt']} {FORMAT_NOTE[lang]}"
        user = task
        inputs = {}
        kind = "tutorial"
    body = {
        "model": doc["model"],
        "reasoning": {"effort": MODELS[doc["model"]]["effort"]},
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "input": [{"role": "user", "content": user}],
    }
    return {"kind": kind, "task": task, "inputs": inputs, "body": body}


def post(path: str, body: dict | None, key: str) -> tuple[int, dict, float]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"{API}/{path}",
        data=data,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            status, payload = resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        status = exc.code
        try:
            payload = json.load(exc)
        except ValueError:
            payload = {"error": {"message": f"HTTP {exc.code}, non-JSON body"}}
    return status, payload, (time.perf_counter() - start) * 1000


def output_text(response: dict) -> str:
    out = []
    for item in response.get("output", []):
        for part in item.get("content", []) or []:
            if part.get("type") == "output_text":
                out.append(part.get("text", ""))
    return "".join(out)


def cost(model: str, usage: dict) -> float:
    p = MODELS[model]
    return (
        usage.get("input_tokens", 0) * p["input"] + usage.get("output_tokens", 0) * p["output"]
    ) / 1e6


SECRET = re.compile(r"sk-[A-Za-z0-9_-]{8,}")


def yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # JSON strings are valid YAML scalars


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", action="store_true", help="call the API (needs OPENAI_API_KEY)")
    ap.add_argument(
        "--spent", type=float, default=0.0, help="USD already spent in earlier runs (budget guard)"
    )
    args = ap.parse_args()
    key = os.environ.get("OPENAI_API_KEY", "")
    if args.live and not key:
        print("OPENAI_API_KEY is not set; refusing to run live.", file=sys.stderr)
        return 2

    if args.live:
        status, models, _ = post("models", None, key)
        available = {m["id"] for m in models.get("data", [])} if status == 200 else set()
        missing = [m for m in MODELS if m not in available]
        if missing:
            print(f"models not available to this key: {missing}", file=sys.stderr)
            return 1

    cache: dict = {}
    spent, calls, tokens_in, tokens_out = args.spent, 0, 0, 0
    entries = []
    for doc in DOCS:
        plan = build(doc, cache)
        model = doc["model"]
        prompt_chars = len(plan["body"]["input"][0]["content"])
        est_in = prompt_chars // 3  # conservative: about 3 characters per token (assumption)
        worst = (
            est_in * MODELS[model]["input"] + MAX_OUTPUT_TOKENS * MODELS[model]["output"]
        ) / 1e6
        if spent + worst > MAX_USD:
            print(f"budget guard: skip {doc['id']} (spent ${spent:.4f}, worst ${worst:.4f})")
            continue
        if not args.live:
            print(f"[dry] {doc['id']}: {model}, prompt {prompt_chars} chars, worst ${worst:.3f}")
            spent += worst
            continue
        status, response, ms = post("responses", plan["body"], key)
        calls += 1
        usage = response.get("usage") or {}
        c = cost(model, usage)
        spent += c
        tokens_in += usage.get("input_tokens", 0)
        tokens_out += usage.get("output_tokens", 0)
        text = output_text(response)
        print(
            f"{doc['id']}: HTTP {status}, {ms / 1000:.1f} s, "
            f"in={usage.get('input_tokens')} out={usage.get('output_tokens')} ${c:.4f}"
        )
        if status != 200 or not text.strip():
            print(f"  no document: {json.dumps(response.get('error'))}", file=sys.stderr)
            continue
        if key in text or SECRET.search(text):
            print(f"  refusing to write {doc['id']}: key-like string in output", file=sys.stderr)
            continue
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{doc['id']}.md").write_text(text.rstrip() + "\n", encoding="utf-8")
        entries.append(
            {
                "file": f"{doc['id']}.md",
                "kind": plan["kind"],
                "language": doc["lang"],
                "model": model,
                "response_model": response.get("model", ""),
                "reasoning_effort": MODELS[model]["effort"],
                "date": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
                "prompt": plan["task"],
                "inputs": plan["inputs"],
                "usage": {k: usage.get(k) for k in ("input_tokens", "output_tokens")},
                "estimated_usd": round(c, 4),
            }
        )

    label = "estimated worst case" if not args.live else "spent"
    print(
        f"documents: {len(entries) if args.live else len(DOCS)}, calls: {calls}, "
        f"tokens in/out: {tokens_in}/{tokens_out}, {label}: ${spent:.4f}"
    )
    if args.live and entries:
        write_manifest(entries, spent, calls, tokens_in, tokens_out)
    return 0


def write_manifest(entries: list[dict], spent: float, calls: int, t_in: int, t_out: int) -> None:
    lines = [
        "# AI-written documents for brainlint QA (issue #7). Generated by",
        "# scripts/generate_ai_docs.py; do not edit by hand.",
        "license: >-",
        "  Generated with the OpenAI API for the brainlint project. Inputs are the owner's own",
        "  repositories (Airlint, MIT; brainlint). Use for brainlint QA and research.",
        "prompt_note: >-",
        "  For reviewer guides the model received the prompt below, followed by the repository",
        "  context: file tree, the listed files and the listed modules' docstrings, all read at",
        "  the recorded commit (see generate_ai_docs.py, repo_inputs).",
        f"spend: {{calls: {calls}, input_tokens: {t_in}, output_tokens: {t_out}, "
        f"estimated_usd: {spent:.4f}}}",
        "documents:",
    ]
    for e in entries:
        lines.append(f"  - file: {e['file']}")
        for k in ("kind", "language", "model", "response_model", "reasoning_effort", "date"):
            lines.append(f"    {k}: {yaml_str(str(e[k]))}")
        lines.append(f"    prompt: {yaml_str(e['prompt'])}")
        if e["inputs"]:
            lines.append(f"    repository: {e['inputs']['repository']}")
            lines.append(f"    commit: {e['inputs']['commit']}")
            lines.append("    input_files:")
            lines += [f"      - {f}" for f in e["inputs"]["files"]]
        else:
            lines.append("    input_files: []")
        lines.append(f"    usage: {json.dumps(e['usage'])}")
        lines.append(f"    estimated_usd: {e['estimated_usd']}")
    (OUT / "manifest.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'manifest.yaml'}")


if __name__ == "__main__":
    sys.exit(main())
