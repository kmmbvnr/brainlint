from __future__ import annotations

import socket
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
EN_CONFIG = EXAMPLES / "en" / "brainlint.yaml"
RU_CONFIG = EXAMPLES / "ru" / "brainlint.yaml"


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
