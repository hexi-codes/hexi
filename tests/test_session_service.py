from __future__ import annotations

from hexi.core.domain import Event, StepResult
from hexi.core.loop import RunLoopService
from hexi.core.session_service import SessionService
from hexi.core.runtime import SessionState


class FakeStore:
    def __init__(self) -> None:
        self.states: dict[str, SessionState] = {}
        self.events: dict[str, list[object]] = {}

    def ensure_initialized(self) -> None:
        return None

    def save_state(self, state: SessionState) -> None:
        self.states[state.session_id] = state

    def load_state(self, session_id: str) -> SessionState:
        return self.states[session_id]

    def append_events(self, session_id: str, events: list[object]) -> None:
        self.events.setdefault(session_id, []).extend(events)


class FakeStepService:
    def __init__(self, results: list[StepResult]) -> None:
        self.results = list(results)
        self.tasks: list[str] = []

    def run_once(self, task: str) -> StepResult:
        self.tasks.append(task)
        return self.results.pop(0)


def _result(success: bool) -> StepResult:
    return StepResult(
        success=success,
        events=[
            Event(type="progress", one_line_summary="start", blocking=False, payload={}),
            Event(type="done", one_line_summary="done", blocking=not success, payload={"success": success}),
        ],
    )


def test_session_service_start_and_run_step_persists() -> None:
    step = FakeStepService([_result(True)])
    store = FakeStore()
    sessions = SessionService(loop_service=RunLoopService(step), store=store)

    state = sessions.start(task="task", max_steps=3)
    out = sessions.run_step(session_id=state.session_id)

    assert out.state.status == "completed"
    assert out.events_count == 2
    assert len(store.events[state.session_id]) == 2


def test_session_service_cancel_and_set_task() -> None:
    step = FakeStepService([_result(False)])
    store = FakeStore()
    sessions = SessionService(loop_service=RunLoopService(step), store=store)
    state = sessions.start(task="task", max_steps=3)

    updated = sessions.set_current_task(state.session_id, "next task")
    assert updated.current_task == "next task"

    cancelled = sessions.cancel(state.session_id)
    assert cancelled.status == "cancelled"
    assert cancelled.stop_reason == "cancelled"
