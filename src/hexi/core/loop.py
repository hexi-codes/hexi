from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from .domain import Event
from .runtime import RuntimeEvent, SessionState, StopReason, utc_now_iso, wrap_event
from .service import RunStepService


@dataclass(frozen=True)
class LoopStepOutcome:
    state: SessionState
    runtime_events: list[RuntimeEvent]


class RunLoopService:
    """Supervised multi-step loop built on top of RunStepService."""

    def __init__(self, step_service: RunStepService) -> None:
        self.step_service = step_service

    def new_session(self, task: str, max_steps: int) -> SessionState:
        now = utc_now_iso()
        return SessionState(
            session_id=f"sess-{uuid4().hex[:12]}",
            initial_task=task,
            current_task=task,
            step_index=0,
            max_steps=max_steps,
            status="running",
            stop_reason="none",
            last_success=None,
            created_at=now,
            updated_at=now,
        )

    def run_next(self, state: SessionState, task_override: str | None = None) -> LoopStepOutcome:
        if state.status not in {"running", "waiting_input"}:
            raise RuntimeError(f"session is not runnable in state={state.status}")
        if state.step_index >= state.max_steps:
            bounded = self._with_state(state, status="failed", stop_reason="max_steps")
            return LoopStepOutcome(state=bounded, runtime_events=[])

        task = task_override.strip() if task_override else state.current_task
        if not task:
            raise RuntimeError("empty task for loop step")

        step_no = state.step_index + 1
        run_id = f"run-{step_no:04d}-{uuid4().hex[:8]}"
        step_result = self.step_service.run_once(task)

        wrapped = self._wrap_events(step_result.events, state.session_id, run_id)
        stop_reason, next_status = self._classify_stop(step_result.events, step_result.success, state, step_no)

        next_task = self._next_task(task, step_result.success)
        updated = SessionState(
            session_id=state.session_id,
            initial_task=state.initial_task,
            current_task=next_task,
            step_index=step_no,
            max_steps=state.max_steps,
            status=next_status,
            stop_reason=stop_reason,
            last_success=step_result.success,
            created_at=state.created_at,
            updated_at=utc_now_iso(),
        )
        return LoopStepOutcome(state=updated, runtime_events=wrapped)

    @staticmethod
    def _wrap_events(events: list[Event], session_id: str, run_id: str) -> list[RuntimeEvent]:
        out: list[RuntimeEvent] = []
        for idx, event in enumerate(events, start=1):
            out.append(wrap_event(event, session_id=session_id, run_id=run_id, seq=idx))
        return out

    @staticmethod
    def _classify_stop(
        events: list[Event],
        success: bool,
        state: SessionState,
        step_no: int,
    ) -> tuple[StopReason, str]:
        if any(e.type == "question" and e.blocking for e in events):
            return "blocking_question", "waiting_input"
        if success:
            return "goal_reached", "completed"
        if step_no >= state.max_steps:
            return "max_steps", "failed"
        if any(e.type == "error" for e in events):
            return "error", "running"
        return "none", "running"

    @staticmethod
    def _next_task(task: str, success: bool) -> str:
        if success:
            return task
        return (
            "Continue the previous task, address reported errors, and keep changes minimal. "
            f"Original task: {task}"
        )

    @staticmethod
    def _with_state(state: SessionState, status: str, stop_reason: StopReason) -> SessionState:
        return SessionState(
            session_id=state.session_id,
            initial_task=state.initial_task,
            current_task=state.current_task,
            step_index=state.step_index,
            max_steps=state.max_steps,
            status=status,
            stop_reason=stop_reason,
            last_success=state.last_success,
            created_at=state.created_at,
            updated_at=utc_now_iso(),
        )
