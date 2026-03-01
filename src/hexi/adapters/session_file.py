from __future__ import annotations

import json
from pathlib import Path

from hexi.core.runtime import RuntimeEvent, SessionState


class FileSessionStore:
    def __init__(self, hexi_dir: Path) -> None:
        self.sessions_dir = hexi_dir / "sessions"

    def ensure_initialized(self) -> None:
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def save_state(self, state: SessionState) -> None:
        self.ensure_initialized()
        self._state_path(state.session_id).write_text(
            json.dumps(state.to_dict(), ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    def load_state(self, session_id: str) -> SessionState:
        path = self._state_path(session_id)
        if not path.exists():
            raise FileNotFoundError(f"session not found: {session_id}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"invalid session file: {path}")
        return SessionState.from_dict(raw)

    def append_events(self, session_id: str, events: list[RuntimeEvent]) -> None:
        self.ensure_initialized()
        with self._events_path(session_id).open("a", encoding="utf-8") as f:
            for event in events:
                f.write(json.dumps(event.to_dict(), ensure_ascii=True) + "\n")

    def load_events(self, session_id: str) -> list[dict[str, object]]:
        path = self._events_path(session_id)
        if not path.exists():
            return []
        out: list[dict[str, object]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                out.append(parsed)
        return out

    def list_session_ids(self) -> list[str]:
        self.ensure_initialized()
        out: list[str] = []
        for child in sorted(self.sessions_dir.iterdir()):
            if not child.is_dir():
                continue
            if (child / "state.json").exists():
                out.append(child.name)
        return out

    def _session_dir(self, session_id: str) -> Path:
        return self.sessions_dir / session_id

    def _state_path(self, session_id: str) -> Path:
        session_dir = self._session_dir(session_id)
        session_dir.mkdir(parents=True, exist_ok=True)
        return session_dir / "state.json"

    def _events_path(self, session_id: str) -> Path:
        session_dir = self._session_dir(session_id)
        session_dir.mkdir(parents=True, exist_ok=True)
        return session_dir / "events.jsonl"
