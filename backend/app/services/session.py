"""In-memory session store."""

from __future__ import annotations

import uuid
from typing import Any

from app.models.state import ProjectState

_sessions: dict[str, ProjectState] = {}


def create_session(specs: str) -> str:
    session_id = str(uuid.uuid4())[:8]
    _sessions[session_id] = {
        "specs": specs,
        "product_backlog": {},
        "architecture": {},
        "repo_path": "",
        "generated_code": {},
        "errors": [],
        "mode": "initial",
        "files_to_generate": [],
        "iteration_count": 0,
        "session_id": session_id,
    }
    return session_id


def get_session(session_id: str) -> ProjectState | None:
    return _sessions.get(session_id)


def update_session(session_id: str, state: ProjectState) -> None:
    _sessions[session_id] = state


def list_sessions() -> list[dict[str, Any]]:
    result = []
    for sid, state in _sessions.items():
        result.append({
            "session_id": sid,
            "mode": state.get("mode", "initial"),
            "files_generated": len(state.get("generated_code", {})),
            "has_errors": bool(state.get("errors")),
        })
    return result
