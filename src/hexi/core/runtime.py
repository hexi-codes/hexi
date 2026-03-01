from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from .domain import Event

RuntimeEventType = Literal[
    "progress",
    "question",
    "review",
    "artifact",
    "error",
    "done",
    "log_chunk",
    "diff",
    "command_status",
    "question_choice",
    "input_request",
]

SessionStatus = Literal["running", "waiting_input", "completed", "failed", "cancelled"]

StopReason = Literal[
    "goal_reached",
    "max_steps",
    "blocking_question",
    "error",
    "cancelled",
    "none",
]


@dataclass(frozen=True)
class RuntimeEvent:
    session_id: str
    run_id: str
    seq: int
    ts: str
    type: RuntimeEventType
    one_line_summary: str
    blocking: bool
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SessionState:
    session_id: str
    initial_task: str
    current_task: str
    step_index: int
    max_steps: int
    status: SessionStatus
    stop_reason: StopReason
    last_success: bool | None
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "SessionState":
        return cls(
            session_id=str(raw["session_id"]),
            initial_task=str(raw["initial_task"]),
            current_task=str(raw.get("current_task", raw["initial_task"])),
            step_index=int(raw.get("step_index", 0)),
            max_steps=int(raw.get("max_steps", 1)),
            status=str(raw.get("status", "running")),
            stop_reason=str(raw.get("stop_reason", "none")),
            last_success=(None if raw.get("last_success") is None else bool(raw.get("last_success"))),
            created_at=str(raw["created_at"]),
            updated_at=str(raw["updated_at"]),
        )


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def wrap_event(event: Event, session_id: str, run_id: str, seq: int) -> RuntimeEvent:
    return RuntimeEvent(
        session_id=session_id,
        run_id=run_id,
        seq=seq,
        ts=utc_now_iso(),
        type=event.type,
        one_line_summary=event.one_line_summary,
        blocking=event.blocking,
        payload=event.payload,
    )
