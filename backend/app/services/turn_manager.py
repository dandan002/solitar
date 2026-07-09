from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.config import get_settings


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
        """Background task that emits placeholder events for Phase 2."""
        try:
            turn.add_event("status", {"state": "transcribing"})
            await asyncio.sleep(0.5)

            turn.add_event("transcript", {"text": "What did I ask?"})
            turn.add_event("status", {"state": "generating"})

            placeholder_tokens = ["This", " is", " a", " placeholder", " response."]
            for token in placeholder_tokens:
                await asyncio.sleep(0.3)
                turn.add_event("token", {"text": token})

            turn.add_event("status", {"state": "synthesizing"})
            await asyncio.sleep(0.5)

            full_text = "".join(placeholder_tokens)
            turn.add_event("final", {"text": full_text, "audioUrl": None})
            turn.done = True
            turn._signal.set()
        except Exception:
            turn.add_event(
                "error",
                {"message": "Something went wrong.", "recoverable": True},
            )
            turn.error = True
            turn.done = True
            turn._signal.set()


turn_manager = TurnManager()
