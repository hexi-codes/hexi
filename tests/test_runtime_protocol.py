from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from hexi.core.domain import Event
from hexi.core.runtime import RuntimeEvent, SessionState, wrap_event


def _load_schema(name: str) -> dict[str, object]:
    path = Path(__file__).resolve().parents[1] / "docs" / "contracts" / name
    return json.loads(path.read_text(encoding="utf-8"))


def _assert_iso_datetime(value: str) -> None:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    assert isinstance(parsed, datetime)


def test_wrap_event_creates_runtime_envelope() -> None:
    ev = Event(type="progress", one_line_summary="start", blocking=False, payload={"k": "v"})
    wrapped = wrap_event(ev, session_id="sess-1", run_id="run-1", seq=3)

    assert wrapped.session_id == "sess-1"
    assert wrapped.run_id == "run-1"
    assert wrapped.seq == 3
    assert wrapped.type == "progress"
    assert wrapped.payload["k"] == "v"
    _assert_iso_datetime(wrapped.ts)


def test_session_state_roundtrip_dict() -> None:
    state = SessionState(
        session_id="s",
        initial_task="t",
        current_task="t2",
        step_index=2,
        max_steps=8,
        status="running",
        stop_reason="none",
        last_success=False,
        created_at="2026-02-22T00:00:00+00:00",
        updated_at="2026-02-22T00:00:01+00:00",
    )
    loaded = SessionState.from_dict(state.to_dict())
    assert loaded == state


def test_runtime_event_matches_json_schema_contract() -> None:
    schema = _load_schema("runtime_event.schema.json")
    event = RuntimeEvent(
        session_id="sess-123",
        run_id="run-123",
        seq=1,
        ts="2026-02-24T00:00:00+00:00",
        type="progress",
        one_line_summary="step started",
        blocking=False,
        payload={"k": "v"},
    ).to_dict()

    required = set(schema["required"])  # type: ignore[index]
    props = schema["properties"]  # type: ignore[index]
    assert set(event.keys()) == required
    assert event["type"] in props["type"]["enum"]  # type: ignore[index]
    assert isinstance(event["session_id"], str) and len(event["session_id"]) >= 1
    assert isinstance(event["run_id"], str) and len(event["run_id"]) >= 1
    assert isinstance(event["seq"], int) and event["seq"] >= 1
    assert isinstance(event["blocking"], bool)
    assert isinstance(event["payload"], dict)
    _assert_iso_datetime(str(event["ts"]))


def test_session_state_matches_json_schema_contract() -> None:
    schema = _load_schema("session_state.schema.json")
    state = SessionState(
        session_id="sess-123",
        initial_task="initial task",
        current_task="current task",
        step_index=2,
        max_steps=6,
        status="running",
        stop_reason="none",
        last_success=None,
        created_at="2026-02-24T00:00:00+00:00",
        updated_at="2026-02-24T00:00:02+00:00",
    ).to_dict()

    required = set(schema["required"])  # type: ignore[index]
    props = schema["properties"]  # type: ignore[index]
    assert set(state.keys()) == required
    assert state["status"] in props["status"]["enum"]  # type: ignore[index]
    assert state["stop_reason"] in props["stop_reason"]["enum"]  # type: ignore[index]
    assert isinstance(state["step_index"], int) and state["step_index"] >= 0
    assert isinstance(state["max_steps"], int) and 1 <= state["max_steps"] <= 50
    assert state["last_success"] is None
    _assert_iso_datetime(str(state["created_at"]))
    _assert_iso_datetime(str(state["updated_at"]))
