from __future__ import annotations

import json
from pathlib import Path

import pytest

from hexi.adapters.session_file import FileSessionStore
from hexi.core.runtime import RuntimeEvent, SessionState


def _state() -> SessionState:
    return SessionState(
        session_id="sess-abc",
        initial_task="task",
        current_task="task",
        step_index=1,
        max_steps=3,
        status="running",
        stop_reason="none",
        last_success=None,
        created_at="2026-02-22T00:00:00+00:00",
        updated_at="2026-02-22T00:00:00+00:00",
    )


def test_session_store_state_and_events_roundtrip(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    store.ensure_initialized()

    state = _state()
    store.save_state(state)
    loaded = store.load_state("sess-abc")
    assert loaded.session_id == "sess-abc"
    assert loaded.max_steps == 3

    events = [
        RuntimeEvent(
            session_id="sess-abc",
            run_id="run-0001",
            seq=1,
            ts="2026-02-22T00:00:00+00:00",
            type="progress",
            one_line_summary="step start",
            blocking=False,
            payload={"a": 1},
        )
    ]
    store.append_events("sess-abc", events)
    loaded_events = store.load_events("sess-abc")
    assert len(loaded_events) == 1
    assert loaded_events[0]["run_id"] == "run-0001"


def test_session_store_load_events_missing_returns_empty(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    assert store.load_events("missing-session") == []


def test_session_store_load_state_missing_raises(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    try:
        store.load_state("missing-session")
    except FileNotFoundError as exc:
        assert "session not found" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected FileNotFoundError")


def test_session_store_appends_events_in_order(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    store.ensure_initialized()
    store.save_state(_state())

    e1 = RuntimeEvent(
        session_id="sess-abc",
        run_id="run-0001",
        seq=1,
        ts="2026-02-22T00:00:00+00:00",
        type="progress",
        one_line_summary="a",
        blocking=False,
        payload={},
    )
    e2 = RuntimeEvent(
        session_id="sess-abc",
        run_id="run-0002",
        seq=1,
        ts="2026-02-22T00:00:01+00:00",
        type="done",
        one_line_summary="b",
        blocking=False,
        payload={"success": True},
    )
    store.append_events("sess-abc", [e1])
    store.append_events("sess-abc", [e2])
    loaded = store.load_events("sess-abc")
    assert [ev["run_id"] for ev in loaded] == ["run-0001", "run-0002"]


def test_session_store_invalid_state_shape_raises_value_error(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    store.ensure_initialized()
    state_path = store._state_path("sess-bad")  # type: ignore[attr-defined]
    state_path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid session file"):
        store.load_state("sess-bad")


def test_session_store_invalid_events_json_raises(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    store.ensure_initialized()
    events_path = store._events_path("sess-bad")  # type: ignore[attr-defined]
    events_path.write_text("{not json}\\n", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        store.load_events("sess-bad")


def test_session_store_lists_only_sessions_with_state(tmp_path: Path) -> None:
    store = FileSessionStore(tmp_path / ".hexi")
    store.ensure_initialized()
    store.save_state(_state())
    orphan = tmp_path / ".hexi" / "sessions" / "orphan"
    orphan.mkdir(parents=True, exist_ok=True)

    assert store.list_session_ids() == ["sess-abc"]
