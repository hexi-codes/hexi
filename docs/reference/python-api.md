# Python API Reference

## Core domain

`hexi.core.domain`:

- `Event`
- `Thread`
- `ModelConfig`
- `Policy`
- `StepResult`

## Core ports

`hexi.core.ports`:

- `ModelPort`
- `WorkspacePort`
- `ExecPort`
- `EventSinkPort`
- `MemoryPort`

## Core service

`hexi.core.service.RunStepService`

Primary method:

```python
run_once(task: str) -> StepResult
```

`hexi.core.loop.RunLoopService`

Primary methods:

```python
new_session(task: str, max_steps: int) -> SessionState
run_next(state: SessionState, task_override: str | None = None) -> LoopStepOutcome
```

Runtime protocol types live in `hexi.core.runtime`:

- `RuntimeEvent`
- `SessionState`

`hexi.core.session_service.SessionService`

Primary methods:

```python
start(task: str, max_steps: int) -> SessionState
run_step(session_id: str, task_override: str | None = None) -> SessionStepResult
cancel(session_id: str) -> SessionState
set_current_task(session_id: str, task: str) -> SessionState
```

`hexi.core.session_query_service.SessionQueryService`

Primary methods:

```python
list_sessions() -> list[SessionSnapshot]
get_state(session_id: str) -> SessionState
get_events(session_id: str) -> list[dict[str, object]]
```

## Key adapters

- `hexi.adapters.memory_file.FileMemory`
- `hexi.adapters.workspace_local_git.LocalGitWorkspace`
- `hexi.adapters.exec_local.LocalExec`
- `hexi.adapters.events_console.ConsoleEventSink`
- `hexi.adapters.model_openrouter_http.OpenRouterHTTPModel`
- `hexi.adapters.model_openrouter_sdk.OpenRouterSDKModel`
