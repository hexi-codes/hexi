from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from hexi.cli import _copy_template, _workspace_and_memory, app
import json

from hexi.core.domain import Event, ModelConfig, StepResult
from hexi.core.runtime import SessionState

runner = CliRunner()


class FakeWS:
    def __init__(self, root: Path) -> None:
        self._root = root

    def repo_root(self) -> Path:
        return self._root

    def is_git_repo(self) -> bool:
        return True

    def git_diff(self, max_chars: int) -> str:
        return "diff-content"


class FakeMemory:
    def __init__(self, root: Path, provider: str = "openai_compat", key_source: str | None = None) -> None:
        self.root = root
        self.provider = provider
        self._key_source = key_source
        self.config_path = root / ".hexi/config.toml"
        self.local_config_path = root / ".hexi/local.toml"
        self.runlog_path = root / ".hexi/runlog.jsonl"
        self.onboard_written: tuple[str, str, str | None, str | None] | None = None

    def ensure_initialized(self) -> None:
        return None

    def load_model_config(self) -> ModelConfig:
        return ModelConfig(provider=self.provider, model="m", base_url="u")

    def resolve_api_key(self, provider: str) -> tuple[str | None, str | None]:
        if self._key_source is None:
            return None, None
        return "k", self._key_source

    def apply_api_key_to_env(self, provider: str) -> str | None:
        return self._key_source

    def write_local_onboarding(self, provider: str, model: str, api_style: str | None, api_key: str | None) -> None:
        self.onboard_written = (provider, model, api_style, api_key)


def test_cli_init_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mem = FakeMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._bootstrap_memory", lambda: (mem, tmp_path, True))

    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0
    assert "Initialized Hexi" in result.stdout


def test_cli_diff_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))

    result = runner.invoke(app, ["diff"])
    assert result.exit_code == 0
    assert "diff-content" in result.stdout


def test_cli_doctor_warns_when_key_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mem = FakeMemory(tmp_path, provider="openrouter_http", key_source=None)
    monkeypatch.setattr("hexi.cli._bootstrap_memory", lambda: (mem, tmp_path, True))

    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 1
    assert "Missing API key" in result.stdout


def test_cli_doctor_passes_with_local_key(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mem = FakeMemory(tmp_path, provider="openrouter_http", key_source="local")
    monkeypatch.setattr("hexi.cli._bootstrap_memory", lambda: (mem, tmp_path, True))

    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "API key source: local" in result.stdout


def test_cli_doctor_bootstrap_mode_without_git(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mem = FakeMemory(tmp_path, provider="openrouter_http", key_source="local")
    monkeypatch.setattr("hexi.cli._bootstrap_memory", lambda: (mem, tmp_path, False))

    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "No git repository yet (bootstrap mode)" in result.stdout


def test_cli_onboard_writes_local_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mem = FakeMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._bootstrap_memory", lambda: (mem, tmp_path, True))

    user_input = "openrouter_http\nopenai/gpt-4o-mini\nopenai\ny\nabc123\n"
    result = runner.invoke(app, ["onboard"], input=user_input)

    assert result.exit_code == 0
    assert mem.onboard_written == ("openrouter_http", "openai/gpt-4o-mini", "openai", "abc123")


def test_cli_init_bootstrap_mode_without_git(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    mem = FakeMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._bootstrap_memory", lambda: (mem, tmp_path, False))

    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0
    assert "Bootstrap Mode" in result.stdout


def test_cli_plan_check_valid_inline_json() -> None:
    payload = (
        '{'
        '"summary":"one step",'
        '"actions":[{"kind":"write","path":"a.txt","content":"x"},{"kind":"run","command":"pytest -q"}]'
        '}'
    )
    result = runner.invoke(app, ["plan-check", "--json", payload])
    assert result.exit_code == 0
    assert "Plan Check Passed" in result.stdout
    assert "write" in result.stdout
    assert "run" in result.stdout


def test_cli_plan_check_invalid_inline_json() -> None:
    result = runner.invoke(app, ["plan-check", "--json", '{"summary":"x","actions":[] }'])
    assert result.exit_code == 1
    assert "Plan Check Failed" in result.stdout


def test_copy_template_uses_packaged_resources_when_local_roots_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("hexi.cli._local_template_roots", lambda: [])
    destination = tmp_path / "out"
    _copy_template("hexi-python-lib", destination, force=False)
    assert (destination / "pyproject.toml").exists()
    assert (destination / ".hexi" / "config.toml").exists()


def test_workspace_and_memory_bootstraps_without_git(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    ws, memory = _workspace_and_memory()
    assert ws.repo_root() == tmp_path.resolve()
    assert ws.is_git_repo() is False
    assert memory.hexi_dir == tmp_path / ".hexi"


def test_cli_apply_executes_valid_plan(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))

    captured: dict[str, object] = {}

    class FakeApplyService:
        def __init__(self, model, workspace, executor, events, memory) -> None:  # type: ignore[no-untyped-def]
            captured["workspace"] = workspace
            captured["memory"] = memory

        def run_plan(self, task: str, plan, source: str) -> StepResult:  # type: ignore[no-untyped-def]
            captured["task"] = task
            captured["summary"] = plan.summary
            captured["actions"] = len(plan.actions)
            captured["source"] = source
            return StepResult(success=True, events=[])

    monkeypatch.setattr("hexi.cli.RunStepService", FakeApplyService)

    plan_file = tmp_path / "plan.json"
    plan_file.write_text(
        '{"summary":"manual","actions":[{"kind":"emit","event_type":"progress","message":"ok","blocking":false,"payload":{}}]}',
        encoding="utf-8",
    )

    result = runner.invoke(app, ["apply", "--plan", str(plan_file), "--task", "debug apply"])
    assert result.exit_code == 0
    assert captured["task"] == "debug apply"
    assert captured["summary"] == "manual"
    assert captured["actions"] == 1
    assert str(captured["source"]) == str(plan_file)


def test_cli_apply_fails_on_invalid_plan(tmp_path: Path) -> None:
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("{not json", encoding="utf-8")
    result = runner.invoke(app, ["apply", "--plan", str(bad_file)])
    assert result.exit_code == 1
    assert "Apply Failed" in result.stdout


class FakeLoopMemory(FakeMemory):
    def __init__(self, root: Path) -> None:
        super().__init__(root)
        self.hexi_dir = root / ".hexi"
        self.hexi_dir.mkdir(parents=True, exist_ok=True)


class FakeSessionService:
    def __init__(self) -> None:
        self._used = False

    def start(self, task: str, max_steps: int) -> SessionState:
        return SessionState(
            session_id="sess-test",
            initial_task=task,
            current_task=task,
            step_index=0,
            max_steps=max_steps,
            status="running",
            stop_reason="none",
            last_success=None,
            created_at="2026-02-22T00:00:00+00:00",
            updated_at="2026-02-22T00:00:00+00:00",
        )

    def run_step(self, session_id: str, task_override: str | None = None):  # type: ignore[no-untyped-def]
        state = self.start(task="x", max_steps=1)
        if self._used:
            return type("StepResult", (), {"state": state, "events_count": 0})()
        self._used = True
        state.step_index = 1
        state.status = "completed"
        state.stop_reason = "goal_reached"
        state.last_success = True
        return type("StepResult", (), {"state": state, "events_count": 0})()

    def cancel(self, session_id: str) -> SessionState:
        state = self.start(task="x", max_steps=1)
        state.status = "cancelled"
        state.stop_reason = "cancelled"
        return state

    def set_current_task(self, session_id: str, task: str) -> SessionState:
        state = self.start(task=task, max_steps=1)
        state.current_task = task
        return state


def test_cli_loop_runs_single_supervised_iteration(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeLoopMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_session_service", lambda ws, memory: FakeSessionService())

    result = runner.invoke(app, ["loop", "do one thing", "--max-steps", "2"])
    assert result.exit_code == 0
    assert "Loop finished: session=sess-test status=completed" in result.stdout


def test_cli_chat_supports_interactive_quit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeLoopMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_session_service", lambda ws, memory: FakeSessionService())

    # First prompt is task, then continue prompt. "n" exits after first step.
    result = runner.invoke(app, ["chat", "--max-steps", "2"], input="build test\nn\n")
    assert result.exit_code == 0
    assert "Hexi Chat Result" in result.stdout


class FakeStepRunner:
    def __init__(self) -> None:
        self.calls = 0

    def run_once(self, task: str) -> StepResult:
        self.calls += 1
        events = [
            Event(type="progress", one_line_summary=f"running {task}", blocking=False, payload={}),
            Event(type="done", one_line_summary="done", blocking=False, payload={"success": True}),
        ]
        return StepResult(success=True, events=events)


def test_cli_loop_writes_session_state_and_events(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeLoopMemory(tmp_path)
    step_runner = FakeStepRunner()

    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_step_service", lambda ws, memory: step_runner)

    result = runner.invoke(app, ["loop", "ship one test", "--max-steps", "2"])
    assert result.exit_code == 0
    assert "Loop finished: session=" in result.stdout

    sessions_root = tmp_path / ".hexi" / "sessions"
    session_dirs = [p for p in sessions_root.iterdir() if p.is_dir()]
    assert len(session_dirs) == 1
    state_file = session_dirs[0] / "state.json"
    events_file = session_dirs[0] / "events.jsonl"
    assert state_file.exists()
    assert events_file.exists()

    state = json.loads(state_file.read_text(encoding="utf-8"))
    assert state["status"] == "completed"
    assert state["step_index"] == 1

    event_lines = [json.loads(line) for line in events_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(event_lines) == 2
    assert event_lines[0]["seq"] == 1
    assert event_lines[1]["seq"] == 2


class WaitingSessionService(FakeSessionService):
    def run_step(self, session_id: str, task_override: str | None = None):  # type: ignore[no-untyped-def]
        state = self.start(task="x", max_steps=1)
        state.step_index = 1
        state.status = "waiting_input"
        state.stop_reason = "blocking_question"
        state.last_success = False
        return type("StepResult", (), {"state": state, "events_count": 0})()


def test_cli_chat_waiting_input_blank_cancels(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ws = FakeWS(tmp_path)
    mem = FakeLoopMemory(tmp_path)
    monkeypatch.setattr("hexi.cli._workspace_and_memory", lambda: (ws, mem))
    monkeypatch.setattr("hexi.cli._build_session_service", lambda ws, memory: WaitingSessionService())

    # task prompt, then blank answer to blocking input -> cancel.
    result = runner.invoke(app, ["chat", "--max-steps", "2"], input="task\n\n")
    assert result.exit_code == 1
    assert "Hexi Chat Result" in result.stdout
