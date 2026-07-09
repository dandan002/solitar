import asyncio
import json

import httpx
from fastapi.testclient import TestClient
from httpx import ASGITransport

from app.main import create_app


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


async def test_placeholder_events_are_emitted():
    app = create_app()
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post(
            "/api/conversation/turn",
            data={"sessionId": "test-session-3"},
            files={"audio": ("audio.webm", b"fake-audio-bytes", "audio/webm")},
        )
        turn_id = create_response.json()["turnId"]

        await asyncio.sleep(3)

        response = await client.get(
            f"/api/conversation/turn/{turn_id}/events?sessionId=test-session-3"
        )
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]

        events = _parse_sse(response.text)
        event_types = [e[0] for e in events]

        assert "status" in event_types
        assert "transcript" in event_types
        assert "token" in event_types
        assert "final" in event_types

        transcript_events = [e for e in events if e[0] == "transcript"]
        assert len(transcript_events) == 1
        assert "text" in transcript_events[0][1]

        final_events = [e for e in events if e[0] == "final"]
        assert len(final_events) == 1
        assert "text" in final_events[0][1]
        assert final_events[0][1]["audioUrl"] is None
