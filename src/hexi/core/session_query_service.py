from __future__ import annotations

from dataclasses import dataclass

from .ports import SessionStorePort
from .runtime import SessionState


@dataclass(frozen=True)
class SessionSnapshot:
    session_id: str
    state: SessionState


class SessionQueryService:
    """Read-oriented session queries over the session storage port."""

    def __init__(self, store: SessionStorePort) -> None:
        self.store = store

    def list_sessions(self) -> list[SessionSnapshot]:
        snapshots: list[SessionSnapshot] = []
        for session_id in self.store.list_session_ids():
            state = self.store.load_state(session_id)
            snapshots.append(SessionSnapshot(session_id=session_id, state=state))
        return snapshots

    def get_state(self, session_id: str) -> SessionState:
        return self.store.load_state(session_id)

    def get_events(self, session_id: str) -> list[dict[str, object]]:
        return self.store.load_events(session_id)
