"""Command line interface: ``brainlint check FILE --personas PERSONAS.yaml``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from pydantic import ValidationError

from brainlint import __version__
from brainlint.backends import (
    NullExtractor,
    OkDecider,
    ReplayDecider,
    ReplayExtractor,
    ReplayFixture,
    ReplayMiss,
)
from brainlint.lang import LANGUAGES
from brainlint.personas import PersonaFileError, load_personas
from brainlint.pipeline import run
from brainlint.report import build_json, write_json, write_text
from brainlint.splitter import load_document, read_source

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_ERROR = 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brainlint",
        description="Lint explanatory texts by simulating readers sentence by sentence.",
    )
    parser.add_argument("--version", action="version", version=f"brainlint {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="check a .md or .txt file")
    check.add_argument("file", help="the article to check (.md, .markdown or .txt)")
    check.add_argument("--personas", required=True, help="persona YAML file")
    check.add_argument("--format", choices=["text", "json"], default="text")
    check.add_argument(
        "--lang",
        choices=["auto", *sorted(LANGUAGES)],
        default="auto",
        help="text language (default: detect)",
    )
    check.add_argument(
        "--replay",
        metavar="FIXTURE",
        help="replay recorded layer responses from a JSON fixture instead of calling a model",
    )
    return parser


def _check(args: argparse.Namespace) -> int:
    document = load_document(args.file, language=args.lang)
    personas = load_personas(args.personas)
    if args.replay:
        fixture = ReplayFixture.load(args.replay)
        extractor, decider = ReplayExtractor(fixture), ReplayDecider(fixture)
    else:
        extractor, decider = NullExtractor(), OkDecider()
    results = run(document, personas, extractor, decider)

    if args.format == "json":
        report = build_json(document, personas, results)
        write_json(sys.stdout, report)
        count = len(report["findings"])
    else:
        count = write_text(sys.stdout, document, personas, results, read_source(args.file))
    return EXIT_FINDINGS if count else EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return _check(args)
    except (OSError, ValueError, ReplayMiss, PersonaFileError, ValidationError) as error:
        print(f"brainlint: error: {error}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
