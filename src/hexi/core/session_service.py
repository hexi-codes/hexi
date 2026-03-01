from __future__ import annotations

from dataclasses import dataclass

from .loop import LoopStepOutcome, RunLoopService
from .ports import SessionStorePort
from .runtime import SessionState, utc_now_iso


@dataclass(frozen=True)
class SessionStepResult:
    state: SessionState
    events_count: int


class SessionService:
    """Application-level session orchestration over loop + persistence ports."""

    def __init__(self, loop_service: RunLoopService, store: SessionStorePort) -> None:
        self.loop_service = loop_service
        self.store = store

    def start(self, task: str, max_steps: int) -> SessionState:
        self.store.ensure_initialized()
        state = self.loop_service.new_session(task=task, max_steps=max_steps)
        self.store.save_state(state)
        return state

    def load(self, session_id: str) -> SessionState:
        return self.store.load_state(session_id)

    def run_step(self, session_id: str, task_override: str | None = None) -> SessionStepResult:
        state = self.store.load_state(session_id)
        outcome: LoopStepOutcome = self.loop_service.run_next(state=state, task_override=task_override)
        self.store.save_state(outcome.state)
        self.store.append_events(outcome.state.session_id, outcome.runtime_events)
        return SessionStepResult(state=outcome.state, events_count=len(outcome.runtime_events))

    def cancel(self, session_id: str) -> SessionState:
        state = self.store.load_state(session_id)
        state.status = "cancelled"
        state.stop_reason = "cancelled"
        state.updated_at = utc_now_iso()
        self.store.save_state(state)
        return state

    def set_current_task(self, session_id: str, task: str) -> SessionState:
        if not task.strip():
            raise ValueError("task cannot be empty")
        state = self.store.load_state(session_id)
        state.current_task = task.strip()
        state.updated_at = utc_now_iso()
        self.store.save_state(state)
        return state
