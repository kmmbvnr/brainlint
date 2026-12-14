"""Metered study runner for #473: marking, smoke, readings (A/B/C), linking, judging."""

import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chunk473
from study473 import (
    DOCS,
    HERE,
    MODEL,
    PROFILES,
    RAW,
    READERS,
    SEEDS,
    encode,
    load,
    marks,
    masked,
    packets,
    params,
    request,
    source,
    tasks,
    validate,
    verify,
)

sys.path.insert(0, str(HERE.parent / "matched-gaps"))
# isort: split
from meter import Ledger

CLAUDE_BIN = "/Users/kmmbvnr/.local/bin/claude"
REPO_ROOT = Path(__file__).resolve().parents[3]
FIRST_PROMPT = (HERE.parent / "long-prompt" / "first.md").read_text(encoding="utf-8")

LINK_PROMPT = """Map each masked reader proposal to at most one shared marked comprehension need
from the same document, using only the physical line number and reason.
Return 0 if the proposal describes a different difficulty than all listed marked needs.
Allow a different line number when the proposal clearly targets the exact same underlying
comprehension barrier as one of the marked needs.
One primary marked need line (or 0) per proposal ID. Do not invent line numbers."""


def load_openai_key():
    if os.environ.get("OPENAI_API_KEY"):
        return
    for candidate in (
        REPO_ROOT / ".env",
        Path("/Users/kmmbvnr/Workspace/Playground/11-brainlint/.env"),
    ):
        if candidate.exists():
            for line in candidate.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def claude_session(folder, model, content, limit, use_bridge=False, timeout=360):
    cmd = [
        CLAUDE_BIN,
        "-p",
        "--model",
        model,
        "--effort",
        "low",
        "--tools",
        "",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--setting-sources",
        "",
        "--system-prompt",
        "Execute the user request.",
        "--max-budget-usd",
        str(limit),
        "--output-format",
        "json",
    ]
    if use_bridge:
        cfg = dict(
            mcpServers=dict(review=dict(command=sys.executable, args=[str(HERE / "bridge473.py")]))
        )
        cmd += ["--mcp-config", encode(cfg), "--allowedTools", "mcp__review__brainlint"]
    proc = subprocess.run(
        cmd, input=content, text=True, cwd=folder, capture_output=True, timeout=timeout
    )
    if proc.returncode != 0 and not proc.stdout.strip():
        return dict(
            input=content,
            output="",
            usage={},
            model={},
            usd=0.0,
            error=True,
            stderr=proc.stderr[-500:],
            denied=0,
            turns=0,
        )
    r = json.loads(proc.stdout)
    return dict(
        input=content,
        output=r.get("result", ""),
        usage=r.get("usage", {}),
        model=r.get("modelUsage", {}),
        usd=r.get("total_cost_usd", 0.0),
        error=bool(r.get("is_error", False)),
        denied=len(r.get("permission_denials", [])),
        turns=r.get("num_turns", 0),
    )


def run_first_readers():
    """Run two independent blind first readers in shuffled document orders."""
    load_openai_key()
    import openai

    RAW.mkdir(parents=True, exist_ok=True)
    ledger = Ledger(RAW / "mark.db", 5_000_000)
    # Two independent reader passes: seed 153 and seed 924 (shuffled order)
    for seed in READERS:
        out_path = HERE / f"first{seed}.json"
        if out_path.exists():
            print(f"first{seed}.json already exists, skipping")
            continue
        order = list(PROFILES)
        random.Random(seed).shuffle(order)
        results = {}
        for k in order:
            raw_path = RAW / f"first-{seed}-{k}.json"
            if not raw_path.exists():
                item_schema = dict(
                    type="object",
                    properties=dict(
                        needs=dict(
                            type="array",
                            items=dict(
                                type="object",
                                properties=dict(
                                    line=dict(type="integer"),
                                    category=dict(type="string", enum=["term", "step", "other"]),
                                    reason=dict(type="string"),
                                ),
                                required=["line", "category", "reason"],
                                additionalProperties=False,
                            ),
                        ),
                        clean_start=dict(type="integer"),
                        clean_end=dict(type="integer"),
                    ),
                    required=["needs", "clean_start", "clean_end"],
                    additionalProperties=False,
                )
                payload = dict(doc_id=k, **source(k))
                user_msg = (
                    "Return JSON with needs (array of {line, category, reason}) and "
                    "clean_start, clean_end (inclusive 1-based physical line bounds of one "
                    "contiguous substantive passage of at least 5 nonblank lines needing no "
                    "intervention; use 0, 0 if none).\n" + encode(payload)
                )
                rate = 10  # gpt-6-astra conservative rate
                bound = (len(user_msg.encode()) + 4096) * 1.25 * rate + 3000 * rate * 5
                row = ledger.reserve(f"first-{seed}-{k}", "gpt-6-astra", int(bound) + 1)
                with openai.OpenAI(max_retries=0, timeout=180) as sdk:
                    res = sdk.responses.create(
                        model="gpt-6-astra",
                        store=False,
                        reasoning=dict(effort="medium"),
                        max_output_tokens=3000,
                        input=[
                            dict(role="system", content=FIRST_PROMPT),
                            dict(role="user", content=user_msg),
                        ],
                        text=dict(
                            format=dict(
                                name="first_marks",
                                type="json_schema",
                                schema=item_schema,
                                strict=True,
                            )
                        ),
                    )
                usage = res.usage.model_dump()
                cost = rate * (
                    usage["input_tokens"]
                    + usage["output_tokens"] * 5
                    + 0.25 * (usage["input_tokens_details"].get("cache_write_tokens") or 0)
                )
                raw_path.write_text(
                    encode(dict(model=res.model, raw=res.output_text, usage=usage, usd=cost / 1e6)),
                    encoding="utf-8",
                )
                ledger.settle(row, cost)
                print(f"first-{seed}-{k}", round(cost / 1e6, 5), flush=True)
            parsed = json.loads(load(raw_path)["raw"])
            n_lines = len(DOCS[k].splitlines())
            seen_lines = set()
            needs = []
            for item in parsed["needs"]:
                ln = item["line"]
                if 1 <= ln <= n_lines and ln not in seen_lines and item["reason"].strip():
                    seen_lines.add(ln)
                    needs.append([ln, item["category"], item["reason"].strip()])
            cs, ce = parsed["clean_start"], parsed["clean_end"]
            clean = [cs, ce] if (1 <= cs <= ce <= n_lines) else []
            results[k] = dict(needs=needs, clean=clean)
        out_path.write_text(
            json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"Wrote {out_path.name}")
    # Print shared mark summary
    total_shared = 0
    for k in PROFILES:
        m = marks(k)
        total_shared += len(m)
        print(f"  {k}: shared={len(m)} lines={sorted(m)}")
    print(f"Total shared first-reader locations: {total_shared}")


def run_freeze():
    """Generate freeze.sha256 covering all frozen inputs, prompts, code, and first marks."""
    files = [
        "chunk473.py",
        "bridge473.py",
        "study473.py",
        "profiles.json",
        "protocol.md",
        "sources.md",
        "first153.json",
        "first924.json",
    ]
    for k in sorted(PROFILES):
        files.append(f"sources/{k}/guide.txt")
        files.append(f"sources/{k}/LICENSE")
    rows = []
    for rel in files:
        h = hashlib.sha256((HERE / rel).read_bytes()).hexdigest()
        rows.append(f"{h}  {rel}")
    (HERE / "freeze.sha256").write_text("\n".join(rows) + "\n", encoding="utf-8")
    verify()
    print(f"Froze {len(rows)} files into freeze.sha256")


def run_probes():
    """Probe OpenAI rate limits for gpt-6-luna and gpt-6-astra and smoke-test Arm C."""
    load_openai_key()
    import openai

    RAW.mkdir(parents=True, exist_ok=True)
    for _seed, model in SEEDS.items():
        p = RAW / f"quota-{model}.json"
        if not p.exists():
            with openai.OpenAI(max_retries=0, timeout=60) as sdk:
                raw_resp = sdk.responses.with_raw_response.create(
                    model=model,
                    store=False,
                    reasoning=dict(effort="low"),
                    max_output_tokens=16,
                    input="Reply OK.",
                )
            hdrs = {k.lower(): v for k, v in raw_resp.headers.items() if "ratelimit" in k.lower()}
            usage = raw_resp.parse().usage.model_dump()
            p.write_text(encode([hdrs, usage]), encoding="utf-8")
            print(f"quota-{model}:", hdrs.get("x-ratelimit-remaining-requests"), flush=True)


def run_trial(t):
    k, a, i = t
    name = f"{k}-{a}-{i}"
    p = RAW / (name + ".json")
    if p.exists():
        return
    ledger = Ledger(RAW / "sonnet.db", 18_000_000)
    limit = 0.30 if a in ("A", "B") else 1.50
    row = ledger.reserve(name, MODEL, int(limit * 1e6))
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        if a in ("A", "B"):
            d = claude_session(tmp, MODEL, request(k, a), limit, use_bridge=False, timeout=200)
        else:
            state = chunk473.init(DOCS[k], PROFILES[k], lang=k[:2])
            state_path = Path(tmp) / "reading.json"
            state_path.write_text(encode(state), encoding="utf-8")
            d = claude_session(tmp, MODEL, "brainlint start", limit, use_bridge=True, timeout=600)
            final_state = json.loads(state_path.read_text(encoding="utf-8"))
            trace_path = Path(tmp) / "trace"
            d["chunks"] = final_state["chunks"]
            d["cursor"] = final_state["cursor"]
            d["complete"] = chunk473.done(final_state)
            d["findings"] = chunk473.report(final_state) if d["complete"] else []
            d["steps"] = final_state["steps"]
            d["trace_len"] = (
                len(trace_path.read_text(encoding="utf-8").splitlines())
                if trace_path.exists()
                else 0
            )
    d["seconds"] = time.monotonic() - start
    p.write_text(encode(d), encoding="utf-8")
    ledger.settle(row, d["usd"] * 1e6)
    status = (
        f"done={d.get('complete')} n={len(d.get('findings', []))}"
        if a == "C"
        else f"err={d['error']}"
    )
    print(
        f"{name:10} {status:22} turns={d['turns']:2} ${d['usd']:.4f} {d['seconds']:.1f}s",
        flush=True,
    )


def run_links():
    """Run two independent blind need-linkers over masked proposals."""
    load_openai_key()
    import openai

    ledger = Ledger(RAW / "link.db", 3_000_000)
    masks = masked(RAW)
    for seed in READERS:
        out_path = HERE / f"links{seed}.json"
        if out_path.exists():
            print(f"links{seed}.json already exists, skipping")
            continue
        order = list(PROFILES)
        random.Random(seed).shuffle(order)
        links = {}
        for k in order:
            g = masks[k]
            if not g["proposals"]:
                links[k] = {}
                continue
            raw_path = RAW / f"link-{seed}-{k}.json"
            if not raw_path.exists():
                schema = dict(
                    type="object",
                    properties=dict(
                        links=dict(
                            type="array",
                            items=dict(
                                type="object",
                                properties=dict(
                                    id=dict(type="string"),
                                    need_line=dict(type="integer"),
                                ),
                                required=["id", "need_line"],
                                additionalProperties=False,
                            ),
                        )
                    ),
                    required=["links"],
                    additionalProperties=False,
                )
                payload = dict(
                    doc_id=k,
                    marked_needs={
                        str(ln): [x[1], x[2], y[2]] for ln, (x, y) in sorted(g["needs"].items())
                    },
                    proposals=g["proposals"],
                )
                user_msg = encode(payload)
                rate = 0.1 if seed == 153 else 10
                model = "gpt-6-luna" if seed == 153 else "gpt-6-astra"
                bound = (len(user_msg.encode()) + 2048) * 1.25 * rate + 2500 * rate * 5
                row = ledger.reserve(f"link-{seed}-{k}", model, int(bound) + 1)
                with openai.OpenAI(max_retries=0, timeout=180) as sdk:
                    res = sdk.responses.create(
                        model=model,
                        store=False,
                        reasoning=dict(effort="low"),
                        max_output_tokens=2500,
                        input=[
                            dict(role="system", content=LINK_PROMPT),
                            dict(role="user", content=user_msg),
                        ],
                        text=dict(
                            format=dict(
                                name="need_links", type="json_schema", schema=schema, strict=True
                            )
                        ),
                    )
                usage = res.usage.model_dump()
                cost = rate * (
                    usage["input_tokens"]
                    + usage["output_tokens"] * 5
                    + 0.25 * (usage["input_tokens_details"].get("cache_write_tokens") or 0)
                )
                raw_path.write_text(
                    encode(dict(model=res.model, raw=res.output_text, usage=usage, usd=cost / 1e6)),
                    encoding="utf-8",
                )
                ledger.settle(row, cost)
                print(f"link-{seed}-{k}", model, round(cost / 1e6, 5), flush=True)
            rows = json.loads(load(raw_path)["raw"])["links"]
            valid_lines = set(g["needs"]) | {0}
            mapping = {}
            for r in rows:
                uid = r["id"]
                if uid in g["proposals"]:
                    mapping[uid] = r["need_line"] if r["need_line"] in valid_lines else 0
            for uid in g["proposals"]:
                mapping.setdefault(uid, 0)
            links[k] = mapping
        out_path.write_text(
            json.dumps(links, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"Wrote {out_path.name}")


def run_judge(t):
    load_openai_key()
    import openai

    s, i, p = t
    data = params(p, s)
    ledger = Ledger(RAW / "judge.db", 15_000_000)
    rate = 10 if s == 428 else 0.1
    bound = (len(encode(data).encode()) + 4096) * 1.25 * rate + 3800 * rate * 5
    for j in range(3):
        name = f"vote-{s}-{i}-{j}"
        path = RAW / (name + ".json")
        if not path.exists():
            row = ledger.reserve(name, SEEDS[s], int(bound) + 1)
            with openai.OpenAI(max_retries=0, timeout=180) as sdk:
                res = sdk.responses.create(**data)
            usage = res.usage.model_dump()
            cost = rate * (
                usage["input_tokens"]
                + usage["output_tokens"] * 5
                + 0.25 * (usage["input_tokens_details"].get("cache_write_tokens") or 0)
            )
            assert cost <= bound
            path.write_text(
                encode(dict(model=res.model, raw=res.output_text, usage=usage, usd=cost / 1e6)),
                encoding="utf-8",
            )
            ledger.settle(row, cost)
            print(name, round(cost / 1e6, 6), flush=True)
        try:
            validate(p, load(path)["raw"])
            return
        except (AssertionError, KeyError, ValueError):
            pass
    raise ValueError(name)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--first":
        run_first_readers()
    elif mode == "--freeze":
        run_freeze()
    elif mode == "--probe":
        verify()
        run_probes()
    elif mode == "--smoke":
        verify()
        RAW.mkdir(parents=True, exist_ok=True)
        run_trial(("ru3", "C", 1))
    elif mode == "--read":
        verify()
        RAW.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(run_trial, tasks()))
    elif mode == "--link":
        verify()
        run_links()
    elif mode == "--judge":
        verify()
        todo = [(s, i, p) for s in SEEDS for i, p in enumerate(packets(RAW, s))]
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(run_judge, todo))
    else:
        raise SystemExit(
            "Usage: run473.py --first | --freeze | --probe | --smoke | --read | --link | --judge"
        )
