from __future__ import annotations

from hexi.core.runtime import SessionState
from hexi.core.session_query_service import SessionQueryService


class FakeStore:
    def __init__(self) -> None:
        self.state = SessionState(
            session_id="sess-1",
            initial_task="t",
            current_task="t",
            step_index=1,
            max_steps=3,
            status="running",
            stop_reason="none",
            last_success=None,
            created_at="2026-02-24T00:00:00+00:00",
            updated_at="2026-02-24T00:00:01+00:00",
        )

    def ensure_initialized(self) -> None:
        return None

    def save_state(self, state: SessionState) -> None:
        self.state = state

    def load_state(self, session_id: str) -> SessionState:
        return self.state

    def append_events(self, session_id: str, events):  # type: ignore[no-untyped-def]
        return None

    def load_events(self, session_id: str) -> list[dict[str, object]]:
        return [{"session_id": session_id, "type": "done"}]

    def list_session_ids(self) -> list[str]:
        return ["sess-1"]


def test_session_query_service_list_sessions_and_fetch_details() -> None:
    store = FakeStore()
    svc = SessionQueryService(store=store)

    snapshots = svc.list_sessions()
    assert len(snapshots) == 1
    assert snapshots[0].session_id == "sess-1"
    assert snapshots[0].state.step_index == 1

    state = svc.get_state("sess-1")
    assert state.session_id == "sess-1"

    events = svc.get_events("sess-1")
    assert events == [{"session_id": "sess-1", "type": "done"}]
