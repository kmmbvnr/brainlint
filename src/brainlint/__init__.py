"""brainlint: a prose linter for explanatory texts that simulates readers."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("brainlint")
except PackageNotFoundError:  # pragma: no cover - running from a source tree
    __version__ = "0.0.0"
