from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Session:
    session_id: str
    transcript: list[dict] = field(default_factory=list)
    summary: str = ""
    recent_messages: list[dict] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self._sessions: dict[str, Session] = {}

    def get_or_create(self, session_id: str) -> Session:
        if session_id not in self._sessions:
            self._sessions[session_id] = Session(session_id=session_id)
        return self._sessions[session_id]

    def get(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)


session_store = SessionStore()
