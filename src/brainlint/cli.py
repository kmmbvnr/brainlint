"""Command line: ``brainlint check PATH... [options]`` (Airlint's interface, D8).

Exit codes: 0 = no findings, 1 = findings, 2 = error (bad config, unreadable input, ...).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from brainlint import __version__
from brainlint.backends import (
    BackendError,
    RecordedExtraction,
    Recorder,
    build_backends,
    recording_source,
    save_recording,
)
from brainlint.config import BACKENDS, DECIDERS, ConfigError, load_config
from brainlint.init import CONFIG_NAME, initialize
from brainlint.lang import available_languages
from brainlint.linter import LintResult, lint
from brainlint.passage import format_passage_review, passage_review, review_status
from brainlint.profile_priors import ProfileCache
from brainlint.report import format_explain, format_json, format_reader_summary, format_text
from brainlint.rules import REGISTRY
from brainlint.shorten import format_shorten_json, format_shorten_text, shorten_document
from brainlint.sources import STDIN, STDIN_NAME, SourceError, expand_paths, read_source

EXIT_CLEAN, EXIT_FINDINGS, EXIT_ERROR = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brainlint",
        description="A prose linter for explanatory texts that simulates readers.",
    )
    parser.add_argument("--version", action="version", version=f"brainlint {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="set up a reader interactively in ./brainlint.yaml")
    check = sub.add_parser("check", help="lint .txt/.md/.rst files, directories, or stdin (-)")
    check.add_argument(
        "--profile-priors",
        metavar="FILE",
        help="replay experimental reader priors from a separate JSON cache",
    )
    check.add_argument("paths", nargs="+", metavar="PATH")
    check.add_argument("--format", choices=("text", "json"), default="text")
    check.add_argument(
        "--config",
        metavar="FILE",
        help="settings file (default: ./brainlint.yaml if present, otherwise the built-in reader)",
    )
    check.add_argument(
        "--lang", choices=available_languages(), help="language of the texts (default: en)"
    )
    check.add_argument(
        "--stdin-format",
        choices=("text", "md", "rst"),
        default="text",
        help="how to read stdin (-): plain text, Markdown or reStructuredText",
    )
    check.add_argument(
        "--backend",
        choices=BACKENDS,
        help="openai (#5) or replay (recorded responses, offline)",
    )
    check.add_argument(
        "--decider",
        choices=DECIDERS,
        help="luna (default: Decisions + gpt-6-luna, D28) or code (legacy rules)",
    )
    check.add_argument(
        "--fixtures", metavar="PATH", help="replay fixture file or directory (llm.fixtures)"
    )
    check.add_argument(
        "--record",
        metavar="FILE",
        help="save the extractions of this run as a replay fixture (with --backend openai)",
    )
    check.add_argument(
        "--explain",
        action="store_true",
        help="print the per-sentence load timeline, one column per persona",
    )
    check.add_argument(
        "--reader-summary",
        action="store_true",
        help="show the final reader model; add --explain for all evidence and source quotations",
    )
    check.add_argument(
        "--passage-review",
        action="store_true",
        help="review passage placement using existing off-goal signals (experimental)",
    )
    shorten = sub.add_parser(
        "shorten",
        help="reader-verified shortening with cut log (experimental; never overwrites input)",
    )
    shorten.add_argument("path", metavar="PATH")
    shorten.add_argument(
        "--config", metavar="FILE", help="settings file (default: ./brainlint.yaml)"
    )
    shorten.add_argument("--lang", choices=available_languages(), help="language (default: en)")
    shorten.add_argument("--persona", metavar="ID", help="shorten only for this persona id")
    shorten.add_argument("--format", choices=("text", "json"), default="text")
    shorten.add_argument(
        "--out",
        metavar="FILE",
        help="write shortened output (single persona) or report to a separate file",
    )
    shorten.add_argument(
        "--k",
        type=int,
        default=2,
        help="verification consensus passes per cut (default: 2)",
    )
    shorten.add_argument(
        "--enumerate",
        action="store_true",
        help="test every sentence in reading order instead of LLM cut proposals",
    )
    return parser


def _error(message: str) -> None:
    print(f"brainlint: error: {message}", file=sys.stderr)


def run_check(args: argparse.Namespace) -> int:
    try:
        path = args.config
        if path is None and Path(CONFIG_NAME).exists():
            path = CONFIG_NAME
        config = load_config(
            path,
            known_rules=set(REGISTRY),
            overrides={
                "lang": args.lang,
                "decider": args.decider,
                "llm": {"backend": args.backend, "fixtures": args.fixtures},
            },
        )
        config.require_personas()
        profile_priors = None
        if args.profile_priors:
            if config.backend != "replay":
                raise ConfigError("--profile-priors requires --backend replay")
            profile_priors = ProfileCache.load(args.profile_priors)
        need_extraction = bool(
            args.passage_review or config.decider != "luna" or config.backend != "openai"
        )
        build_backends(
            config, need_extraction=need_extraction
        )  # fail once, before any file, on a missing key or fixture
    except (ConfigError, BackendError) as exc:
        _error(str(exc))
        return EXIT_ERROR

    paths = expand_paths(args.paths)
    if not paths:
        _error("no .txt or .md files found")
        return EXIT_ERROR

    results: list[LintResult] = []
    records: list[RecordedExtraction] = []
    goal_responses = {}
    reader_decisions = {}
    recorded_decider = None
    had_error = False
    for path in paths:
        try:
            source = read_source(path, args.stdin_format)
            extractor, decider = build_backends(
                config, source=source.path, need_extraction=need_extraction
            )
            if args.record:
                file_records = []
                extractor = Recorder(extractor, file_records)
            result = lint(source, config, extractor, decider, profile_priors=profile_priors)
            if args.passage_review:
                result.summary["passage_review"] = passage_review(result)
                result.summary["passage_review_status"] = review_status(result, config, decider)
            results.append(result)
            if args.record:
                if len(paths) > 1:
                    identity = recording_source(source.path)
                    for row in file_records:
                        row.source = identity
                records.extend(file_records)
                if getattr(decider, "goal", None) is not None:
                    goal_responses.update(decider.goal.responses)
                if getattr(decider, "responses", None) is not None:
                    reader_decisions.update(decider.responses)
                    recorded_decider = "luna"
                elif recorded_decider is None:
                    recorded_decider = "code"
        except SourceError as exc:
            _error(str(exc))
            had_error = True
        except BackendError as exc:
            _error(f"{STDIN_NAME if path == STDIN else path}: {exc}")
            had_error = True

    if args.record:
        save_recording(
            args.record,
            records,
            source=", ".join(r.path for r in results),
            config=config,
            goal_responses=goal_responses,
            reader_decisions=reader_decisions,
            decider_kind=recorded_decider,
        )
    if args.format == "json":
        sys.stdout.write(format_json(results))
    elif args.passage_review:
        sys.stdout.write(format_passage_review(results))
    elif args.reader_summary:
        sys.stdout.write(format_reader_summary(results, detailed=args.explain))
    elif args.explain:
        sys.stdout.write(format_explain(results))
    else:
        sys.stdout.write(format_text(results))
    if had_error:
        return EXIT_ERROR
    findings = any(not d.metrics.get("resolution_notice") for r in results for d in r.diagnostics)
    return EXIT_FINDINGS if findings else EXIT_CLEAN


def run_shorten(args: argparse.Namespace) -> int:
    if args.out and Path(args.out).resolve() == Path(args.path).resolve():
        _error("--out must not overwrite the input file in place")
        return EXIT_ERROR
    try:
        path = args.config
        if path is None and Path(CONFIG_NAME).exists():
            path = CONFIG_NAME
        config = load_config(
            path,
            known_rules=set(REGISTRY),
            overrides={"lang": args.lang},
        )
        config.require_personas()
        source = read_source(args.path)
        results = shorten_document(
            source,
            config,
            persona_id=args.persona,
            enumerate_all=args.enumerate,
            k=args.k,
        )
    except (ConfigError, SourceError, BackendError, ValueError, OSError) as exc:
        _error(str(exc))
        return EXIT_ERROR
    output = format_shorten_json(results) if args.format == "json" else format_shorten_text(results)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return EXIT_CLEAN


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse exits 2 on usage errors, 0 on --help/--version
        return int(exc.code or 0)
    if args.command == "init":
        try:
            initialize()
        except (ConfigError, OSError) as exc:
            _error(str(exc))
            return EXIT_ERROR
        except (EOFError, KeyboardInterrupt):
            _error("setup cancelled / настройка отменена")
            return EXIT_ERROR
        return EXIT_CLEAN
    if args.command == "check":
        return run_check(args)
    if args.command == "shorten":
        return run_shorten(args)
    parser.error(f"unknown command {args.command}")  # pragma: no cover
    return EXIT_ERROR  # pragma: no cover
