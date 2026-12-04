"""Replay the passage-continuity study on QA's frozen native inputs."""

from pathlib import Path
from runpy import run_path

from brainlint.backends import build_backends
from brainlint.config import load_config
from brainlint.linter import lint
from brainlint.sources import read_source


def main():
    compare = run_path("docs/research/passage-continuity/replay.py")["compare"]
    folder = Path(__file__).resolve().parent
    for path in sorted(folder.glob("*.rst")):
        lang = path.name[:2]
        replay = {"backend": "replay", "fixtures": str(path.with_suffix(".json"))}
        config = load_config(str(folder / f"{lang}.yaml"), overrides={"lang": lang, "llm": replay})
        result = lint(read_source(str(path)), config, *build_backends(config))
        print(path.stem, len(compare(result)))


if __name__ == "__main__":
    main()
