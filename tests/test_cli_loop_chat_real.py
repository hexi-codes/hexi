from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from hexi.cli import app
from hexi.core.domain import Event, StepResult

runner = CliRunner()


class FakeWS:
    def __init__(self, root: Path) -> None:
        self._root = root

    def repo_root(self) -> Path:
        return self._root


class FakeMemory:
    def __init__(self, root: Path) -> None:
        self.hexi_dir = root / ".hexi"

    def ensure_initialized(self) -> None:
        self.hexi_dir.mkdir(parents=True, exist_ok=True)


class SequenceStepRunner:
    def __init__(self, results: list[StepResult]) -> None:
        self._results = list(results)
        self.tasks: list[str] = []

    def run_once(self, task: str) -> StepResult:
        self.tasks.append(task)
        if not self._results:
            raise RuntimeError("no more prepared results")
        return self._results.pop(0)


def _result(success: bool, *, question_blocking: bool = False, include_error: bool = False) -> StepResult:
    events = [Event(type="progress", one_line_summary="start", blocking=False, payload={})]
    if question_blocking:
        events.append(
            Event(
                type="question",
                one_line_summary="need input",
                blocking=True,
                payload={"prompt": "what next?"},
            )
        )
    if include_error:
        events.append(Event(type="error", one_line_summary="failed", blocking=True, payload={"error": "boom"}))
    events.append(Event(type="done", one_line_summary="done", blocking=not success, payload={"success": success}))
    return StepResult(success=success, events=events)


def _load_single_session_state(tmp_path: Path) -> dict[str, object]:
    sessions_root = tmp_path / ".hexi" / "sessions"
    session_dirs = [p for p in sessions_root.iterdir() if p.is_dir()]
    assert len(session_dirs) == 1
    state_file = session_dirs[0] / "state.json"
    return json.loads(state_file.read_text(encoding="utf-8"))


def test_loop_waiting_input_then_resume_to_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeMemory(tmp_path)
    step = SequenceStepRunner([
        _result(False, question_blocking=True),
        _result(True),
    ])

    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_step_service", lambda ws, memory: step)

    result = runner.invoke(app, ["loop", "initial task", "--max-steps", "3"], input="follow-up instruction\n")
    assert result.exit_code == 0
    assert step.tasks == ["initial task", "follow-up instruction"]

    state = _load_single_session_state(tmp_path)
    assert state["status"] == "completed"
    assert state["step_index"] == 2


def test_loop_waiting_input_blank_cancels(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeMemory(tmp_path)
    step = SequenceStepRunner([_result(False, question_blocking=True)])

    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_step_service", lambda ws, memory: step)

    result = runner.invoke(app, ["loop", "initial task", "--max-steps", "3"], input="\n")
    assert result.exit_code == 1
    assert step.tasks == ["initial task"]

    state = _load_single_session_state(tmp_path)
    assert state["status"] == "cancelled"
    assert state["stop_reason"] == "cancelled"


def test_chat_continue_with_custom_next_task(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeMemory(tmp_path)
    step = SequenceStepRunner([
        _result(False),
        _result(True),
    ])

    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_step_service", lambda ws, memory: step)

    result = runner.invoke(
        app,
        ["chat", "--task", "first task", "--max-steps", "3"],
        input="y\nsecond task\n",
    )
    assert result.exit_code == 0
    assert step.tasks == ["first task", "second task"]

    state = _load_single_session_state(tmp_path)
    assert state["status"] == "completed"
    assert state["step_index"] == 2


def test_chat_waiting_input_blank_cancels(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeMemory(tmp_path)
    step = SequenceStepRunner([_result(False, question_blocking=True)])

    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_step_service", lambda ws, memory: step)

    result = runner.invoke(app, ["chat", "--task", "first task", "--max-steps", "3"], input="\n")
    assert result.exit_code == 1

    state = _load_single_session_state(tmp_path)
    assert state["status"] == "cancelled"
    assert state["stop_reason"] == "cancelled"


def test_chat_rejects_blank_task_option() -> None:
    result = runner.invoke(app, ["chat", "--task", "   "])
    assert result.exit_code == 2
    assert "task cannot be empty" in result.stdout
