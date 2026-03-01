from __future__ import annotations

import pytest

from hexi.core.domain import Event, StepResult
from hexi.core.loop import RunLoopService


class FakeStepService:
    def __init__(self, results: list[StepResult]) -> None:
        self._results = results

    def run_once(self, task: str) -> StepResult:
        return self._results.pop(0)


def _result(success: bool, blocking_question: bool = False) -> StepResult:
    events = [Event(type="progress", one_line_summary="start", blocking=False, payload={})]
    if blocking_question:
        events.append(Event(type="question", one_line_summary="pick option", blocking=True, payload={"options": ["a", "b"]}))
    events.append(Event(type="done", one_line_summary="done", blocking=not success, payload={"success": success}))
    return StepResult(success=success, events=events)


def test_loop_service_stops_on_success() -> None:
    svc = RunLoopService(FakeStepService([_result(True)]))
    state = svc.new_session("task", max_steps=3)

    out = svc.run_next(state)
    assert out.state.status == "completed"
    assert out.state.stop_reason == "goal_reached"
    assert out.state.step_index == 1
    assert len(out.runtime_events) == 2


def test_loop_service_waits_on_blocking_question() -> None:
    svc = RunLoopService(FakeStepService([_result(False, blocking_question=True)]))
    state = svc.new_session("task", max_steps=3)

    out = svc.run_next(state)
    assert out.state.status == "waiting_input"
    assert out.state.stop_reason == "blocking_question"


def test_loop_service_marks_max_steps_failure() -> None:
    svc = RunLoopService(FakeStepService([_result(False)]))
    state = svc.new_session("task", max_steps=1)

    out = svc.run_next(state)
    assert out.state.status == "failed"
    assert out.state.stop_reason == "max_steps"


def test_loop_service_non_runnable_state_raises() -> None:
    svc = RunLoopService(FakeStepService([_result(True)]))
    state = svc.new_session("task", max_steps=2)
    state.status = "completed"
    try:
        svc.run_next(state)
    except RuntimeError as exc:
        assert "not runnable" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected RuntimeError for non-runnable session state")


def test_loop_service_failure_with_error_keeps_running_and_updates_task() -> None:
    events = [
        Event(type="progress", one_line_summary="start", blocking=False, payload={}),
        Event(type="error", one_line_summary="failed", blocking=True, payload={"error": "boom"}),
        Event(type="done", one_line_summary="done", blocking=True, payload={"success": False}),
    ]
    svc = RunLoopService(FakeStepService([StepResult(success=False, events=events)]))
    state = svc.new_session("original task", max_steps=3)

    out = svc.run_next(state)
    assert out.state.status == "running"
    assert out.state.stop_reason == "error"
    assert out.state.current_task.startswith("Continue the previous task")
    assert out.runtime_events[0].seq == 1
    assert out.runtime_events[-1].seq == len(out.runtime_events)
    assert all(ev.run_id == out.runtime_events[0].run_id for ev in out.runtime_events)


def test_loop_service_whitespace_override_rejected() -> None:
    svc = RunLoopService(FakeStepService([_result(True)]))
    state = svc.new_session("task", max_steps=2)
    with pytest.raises(RuntimeError, match="empty task"):
        svc.run_next(state, task_override="   ")
