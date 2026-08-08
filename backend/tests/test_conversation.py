import asyncio
import json

import httpx
from fastapi.testclient import TestClient
from httpx import ASGITransport

from app.main import create_app
from app.services.ollama import ChatChunk


def test_create_turn_returns_turn_id():
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/conversation/turn",
        data={"sessionId": "test-session"},
        files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
    )

    assert response.status_code == 200
    body = response.json()
    assert "turnId" in body
    assert isinstance(body["turnId"], str)
    assert len(body["turnId"]) > 0


def test_create_turn_creates_session():
    app = create_app()
    client = TestClient(app)

    client.post(
        "/api/conversation/turn",
        data={"sessionId": "test-session-2"},
        files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
    )

    from app.services.session_store import session_store

    session = session_store.get("test-session-2")
    assert session is not None
    assert session.session_id == "test-session-2"


def test_create_turn_sanitizes_path_traversal_session_id():
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/conversation/turn",
        data={"sessionId": "../../outside"},
        files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
    )

    assert response.status_code == 200
    turn_id = response.json()["turnId"]

    from app.services.turn_manager import turn_manager as tm

    turn = tm.get(turn_id)
    assert turn is not None
    assert ".." not in str(turn.audio_path)
    assert turn.audio_path.parent.name == "outside"


def test_create_turn_rejects_dot_session_id():
    app = create_app()
    client = TestClient(app)

    response = client.post(
        "/api/conversation/turn",
        data={"sessionId": "."},
        files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
    )

    assert response.status_code == 400


def test_stream_events_returns_404_for_unknown_turn():
    app = create_app()
    client = TestClient(app)

    response = client.get("/api/conversation/turn/nonexistent/events?sessionId=test")
    assert response.status_code == 404


def test_stream_events_returns_422_without_session_id():
    app = create_app()
    client = TestClient(app)

    response = client.get("/api/conversation/turn/some-id/events")
    assert response.status_code == 422


def test_stream_events_returns_404_for_wrong_session():
    app = create_app()
    client = TestClient(app)

    create_response = client.post(
        "/api/conversation/turn",
        data={"sessionId": "correct-session"},
        files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
    )
    turn_id = create_response.json()["turnId"]

    response = client.get(
        f"/api/conversation/turn/{turn_id}/events?sessionId=wrong-session"
    )
    assert response.status_code == 404


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw.strip().split("\n\n"):
        lines = block.strip().split("\n")
        if not lines or not lines[0]:
            continue
        event_type = lines[0].removeprefix("event: ")
        data = json.loads(lines[1].removeprefix("data: "))
        events.append((event_type, data))
    return events


async def _create_turn_and_wait(client: httpx.AsyncClient, session_id: str) -> str:
    """Helper: create a turn, wait for the background task to finish, return turnId."""
    create_response = await client.post(
        "/api/conversation/turn",
        data={"sessionId": session_id},
        files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
    )
    turn_id = create_response.json()["turnId"]

    from app.services.turn_manager import turn_manager as tm

    turn = tm.get(turn_id)
    assert turn is not None
    while not turn.done:
        await asyncio.sleep(0.05)

    return turn_id


async def test_stream_emits_ollama_tokens_and_thinking(mock_ollama):
    mock_ollama.chunks = [
        ChatChunk(thinking="Let me think..."),
        ChatChunk(thinking=" about this."),
        ChatChunk(content="Hello"),
        ChatChunk(content=" world"),
    ]

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        turn_id = await _create_turn_and_wait(client, "stream-test")

        response = await client.get(
            f"/api/conversation/turn/{turn_id}/events?sessionId=stream-test"
        )
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]

        events = _parse_sse(response.text)
        event_types = [e[0] for e in events]

        assert "status" in event_types
        assert "transcript" in event_types
        assert "thinking" in event_types
        assert "token" in event_types
        assert "final" in event_types

        thinking_events = [e for e in events if e[0] == "thinking"]
        assert len(thinking_events) == 2
        assert thinking_events[0][1]["text"] == "Let me think..."
        assert thinking_events[1][1]["text"] == " about this."

        token_events = [e for e in events if e[0] == "token"]
        assert len(token_events) == 2
        assert token_events[0][1]["text"] == "Hello"
        assert token_events[1][1]["text"] == " world"

        final_events = [e for e in events if e[0] == "final"]
        assert len(final_events) == 1
        assert final_events[0][1]["text"] == "Hello world"
        assert final_events[0][1]["audioUrl"] is None


async def test_thinking_events_emitted(mock_ollama):
    mock_ollama.chunks = [
        ChatChunk(thinking="Reasoning step."),
        ChatChunk(content="Answer."),
    ]

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        turn_id = await _create_turn_and_wait(client, "thinking-test")
        response = await client.get(
            f"/api/conversation/turn/{turn_id}/events?sessionId=thinking-test"
        )

        events = _parse_sse(response.text)
        thinking_events = [e for e in events if e[0] == "thinking"]
        assert len(thinking_events) == 1
        assert thinking_events[0][1]["text"] == "Reasoning step."


async def test_session_history_accumulates(mock_ollama):
    from app.services.session_store import session_store

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        mock_ollama.chunks = [ChatChunk(content="First answer.")]
        await _create_turn_and_wait(client, "history-test")
        mock_ollama.chunks = [ChatChunk(content="Second answer.")]
        await _create_turn_and_wait(client, "history-test")

        session = session_store.get("history-test")
        assert session is not None
        assert len(session.transcript) == 4
        assert session.transcript[0]["role"] == "user"
        assert session.transcript[1]["role"] == "assistant"
        assert session.transcript[1]["content"] == "First answer."
        assert session.transcript[2]["role"] == "user"
        assert session.transcript[3]["role"] == "assistant"
        assert session.transcript[3]["content"] == "Second answer."

        # Second call should have received the accumulated history + system prompt
        assert len(mock_ollama.calls) == 2
        second_messages = mock_ollama.calls[1]
        assert second_messages[0]["role"] == "system"
        assert len(second_messages) == 4  # system + 3 transcript messages at call time


async def test_ollama_unavailable_emits_error(mock_ollama):
    mock_ollama.error = httpx.ConnectError("Connection refused")

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        turn_id = await _create_turn_and_wait(client, "error-test")
        response = await client.get(
            f"/api/conversation/turn/{turn_id}/events?sessionId=error-test"
        )

        events = _parse_sse(response.text)
        error_events = [e for e in events if e[0] == "error"]
        assert len(error_events) == 1
        assert error_events[0][1]["recoverable"] is True
        assert "Ollama" in error_events[0][1]["message"]

        # User message should have been rolled back from transcript
        from app.services.session_store import session_store

        session = session_store.get("error-test")
        assert session is not None
        assert len(session.transcript) == 0


async def test_ollama_http_error_emits_error(mock_ollama):
    request = httpx.Request("POST", "http://localhost:11434/api/chat")
    mock_ollama.error = httpx.HTTPStatusError(
        "Internal Server Error", request=request, response=httpx.Response(500)
    )

    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        turn_id = await _create_turn_and_wait(client, "http-error-test")
        response = await client.get(
            f"/api/conversation/turn/{turn_id}/events?sessionId=http-error-test"
        )

        events = _parse_sse(response.text)
        error_events = [e for e in events if e[0] == "error"]
        assert len(error_events) == 1
        assert error_events[0][1]["recoverable"] is True
