from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from app.config import get_settings
from app.services.ollama import ollama
from app.services.session_store import session_store

SYSTEM_PROMPT = (
    "You are Solitar, a helpful voice assistant. "
    "Keep responses brief and conversational since they will be spoken aloud."
)


@dataclass
class TurnEvent:
    event: str
    data: dict

    def to_sse(self) -> str:
        return f"event: {self.event}\ndata: {json.dumps(self.data)}\n\n"


@dataclass
class TurnState:
    turn_id: str
    session_id: str
    audio_path: Path
    events: list[TurnEvent] = field(default_factory=list)
    done: bool = False
    error: bool = False
    _signal: asyncio.Event = field(default_factory=asyncio.Event)

    def add_event(self, event: str, data: dict) -> None:
        self.events.append(TurnEvent(event=event, data=data))
        self._signal.set()

    async def stream(self) -> str:
        """Generator yielding SSE-formatted strings for all events."""
        index = 0
        while True:
            while index < len(self.events):
                yield self.events[index].to_sse()
                index += 1
            if self.done:
                return
            self._signal.clear()
            if index < len(self.events):
                continue
            await self._signal.wait()


class TurnManager:
    def __init__(self) -> None:
        self._turns: dict[str, TurnState] = {}
        self._running_tasks: set[asyncio.Task] = set()

    def get(self, turn_id: str) -> TurnState | None:
        return self._turns.get(turn_id)

    @staticmethod
    def _safe_session_dir(session_id: str) -> str:
        """Return a safe single path segment for the session ID.

        Strips any directory components and rejects traversal attempts.
        """
        safe = Path(session_id).name
        if not safe or safe in (".", ".."):
            raise ValueError(f"Invalid session ID: {session_id!r}")
        return safe

    def create_turn(self, session_id: str, audio_bytes: bytes, filename: str) -> TurnState:
        turn_id = str(uuid.uuid4())
        safe_session = self._safe_session_dir(session_id)

        settings = get_settings()
        audio_dir = Path(settings.runtime_dir) / "audio" / safe_session
        audio_dir.mkdir(parents=True, exist_ok=True)
        audio_path = audio_dir / f"{turn_id}{Path(filename).suffix or '.webm'}"
        audio_path.write_bytes(audio_bytes)

        turn = TurnState(turn_id=turn_id, session_id=session_id, audio_path=audio_path)
        self._turns[turn_id] = turn
        return turn

    def start_turn(self, turn: TurnState) -> None:
        task = asyncio.create_task(self.run_turn(turn))
        self._running_tasks.add(task)
        task.add_done_callback(self._running_tasks.discard)

    async def run_turn(self, turn: TurnState) -> None:
        """Background task that runs STT (placeholder), streams LLM tokens, then final."""
        session = session_store.get_or_create(turn.session_id)
        transcript_text = "What did I ask?"
        user_message: dict | None = None

        try:
            turn.add_event("status", {"state": "transcribing"})
            await asyncio.sleep(0.5)

            turn.add_event("transcript", {"text": transcript_text})

            user_message = {"role": "user", "content": transcript_text}
            session.transcript.append(user_message)

            messages = [{"role": "system", "content": SYSTEM_PROMPT}, *session.transcript]
            turn.add_event("status", {"state": "generating"})

            full_text = ""
            async for chunk in ollama.stream_chat(messages):
                if chunk.thinking:
                    turn.add_event("thinking", {"text": chunk.thinking})
                if chunk.content:
                    full_text += chunk.content
                    turn.add_event("token", {"text": chunk.content})

            session.transcript.append({"role": "assistant", "content": full_text})

            turn.add_event("status", {"state": "synthesizing"})
            await asyncio.sleep(0.5)

            turn.add_event("final", {"text": full_text, "audioUrl": None})
            turn.done = True
            turn._signal.set()
        except (httpx.ConnectError, httpx.ConnectTimeout):
            self._rollback_user_message(session, user_message)
            turn.add_event(
                "error",
                {"message": "Assistant is unavailable. Is Ollama running?", "recoverable": True},
            )
            turn.error = True
            turn.done = True
            turn._signal.set()
        except httpx.HTTPStatusError:
            self._rollback_user_message(session, user_message)
            turn.add_event(
                "error",
                {"message": "Assistant returned an error.", "recoverable": True},
            )
            turn.error = True
            turn.done = True
            turn._signal.set()
        except Exception:
            self._rollback_user_message(session, user_message)
            turn.add_event(
                "error",
                {"message": "Something went wrong.", "recoverable": True},
            )
            turn.error = True
            turn.done = True
            turn._signal.set()

    @staticmethod
    def _rollback_user_message(session, user_message: dict | None) -> None:
        """Remove the appended user message so history has no dangling turn."""
        if user_message is None:
            return
        try:
            session.transcript.remove(user_message)
        except ValueError:
            pass


turn_manager = TurnManager()
