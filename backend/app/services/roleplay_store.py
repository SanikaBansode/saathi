"""In-memory roleplay chat store.

Chat messages and pending feedback stay in process memory only. Nothing is written
to the database until the student chooses to save the feedback summary.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class ActiveSession:
    session_id: int
    user_id: int
    scenario_id: str
    difficulty: str
    messages: list[dict[str, str]] = field(default_factory=list)
    bot_turns: int = 0
    ended: bool = False
    feedback: dict[str, Any] | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class RoleplayStore:
    def __init__(self) -> None:
        self._sessions: dict[int, ActiveSession] = {}
        self._lock = threading.Lock()

    def put(self, session: ActiveSession) -> None:
        with self._lock:
            self._sessions[session.session_id] = session

    def get(self, session_id: int, user_id: int) -> ActiveSession | None:
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None or session.user_id != user_id:
            return None
        return session

    def delete_user(self, user_id: int) -> None:
        with self._lock:
            for sid in [sid for sid, s in self._sessions.items() if s.user_id == user_id]:
                self._sessions.pop(sid, None)

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()


roleplay_store = RoleplayStore()
