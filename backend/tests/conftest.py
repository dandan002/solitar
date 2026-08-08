from __future__ import annotations

import pytest

from app.services.ollama import ChatChunk


class FakeOllama:
    """Test double for the Ollama service. Records calls and yields configurable chunks."""

    def __init__(self) -> None:
        self.chunks: list[ChatChunk] = [ChatChunk(content="Hello world")]
        self.error: Exception | None = None
        self.calls: list[list[dict]] = []

    async def stream_chat(self, messages: list[dict]):
        self.calls.append(messages)
        if self.error is not None:
            raise self.error
        for chunk in self.chunks:
            yield chunk


@pytest.fixture(autouse=True)
def mock_ollama(monkeypatch):
    """Replace the ollama singleton with a fake so tests never hit real Ollama."""
    fake = FakeOllama()
    monkeypatch.setattr("app.services.turn_manager.ollama", fake)
    return fake


@pytest.fixture(autouse=True)
def reset_singletons():
    """Clear session_store and turn_manager singletons between tests."""
    from app.services.session_store import session_store
    from app.services.turn_manager import turn_manager

    session_store._sessions.clear()
    turn_manager._turns.clear()
    yield
    session_store._sessions.clear()
    turn_manager._turns.clear()
