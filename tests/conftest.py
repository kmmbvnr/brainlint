from __future__ import annotations

import re
import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
EN_CONFIG = EXAMPLES / "en" / "brainlint.yaml"
RU_CONFIG = EXAMPLES / "ru" / "brainlint.yaml"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        for mark in item.iter_markers("xfail"):
            reason = mark.kwargs.get("reason")
            if (
                mark.kwargs.get("strict") is not True
                or not isinstance(reason, str)
                or not re.search(r"(?<!\w)#[1-9]\d*\b", reason)
            ):
                raise pytest.UsageError(
                    f"{item.nodeid}: xfail requires explicit strict=True and an issue "
                    "reference such as #123 in its reason"
                )


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unit tests never call the network: any outbound connection fails the test."""

    def refuse(*args: object, **kwargs: object) -> None:
        raise NetworkBlocked("unit tests must not open network connections")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture(autouse=True)
def _hermetic_llm_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No API key, no offline flag and a private response cache for every test."""
    for name in ("OPENAI_API_KEY", "OPENAI_BASE_URL", "BRAINLINT_OFFLINE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("BRAINLINT_CACHE", str(tmp_path / "brainlint-cache"))


@pytest.fixture
def examples() -> Path:
    return EXAMPLES
