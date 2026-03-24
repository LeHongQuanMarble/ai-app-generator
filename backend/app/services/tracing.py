"""TraceLogger — Structured Plan/Act/Reason reasoning traces with WebSocket callback."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime
from typing import Any, Callable

from rich.console import Console

console = Console()


class TraceLogger:
    """Reasoning trace recorder for agents.

    Supports 3 phases:
    - Plan  : the agent describes what it will do
    - Act   : the agent executes an action
    - Reason: the agent explains its reasoning / result
    """

    def __init__(self):
        self.traces: list[dict[str, Any]] = []
        self._start_time = time.time()
        self._ws_callback: Callable | None = None

    def set_ws_callback(self, callback: Callable) -> None:
        """Set a WebSocket callback to stream traces in real-time."""
        self._ws_callback = callback

    def clear_ws_callback(self) -> None:
        self._ws_callback = None

    def plan(self, agent: str, message: str, data: Any = None) -> None:
        self._log("Plan", agent, message, data)

    def act(self, agent: str, message: str, data: Any = None) -> None:
        self._log("Act", agent, message, data)

    def reason(self, agent: str, message: str, data: Any = None) -> None:
        self._log("Reason", agent, message, data)

    def _log(self, phase: str, agent: str, message: str, data: Any = None) -> None:
        elapsed = round(time.time() - self._start_time, 2)
        trace = {
            "id": len(self.traces) + 1,
            "timestamp": datetime.now().isoformat(),
            "elapsed_seconds": elapsed,
            "agent": agent,
            "phase": phase,
            "message": message,
        }
        if data is not None:
            trace["data"] = data

        self.traces.append(trace)

        # Console display
        phase_icons = {"Plan": ">>", "Act": "**", "Reason": "=="}
        phase_colors = {"Plan": "cyan", "Act": "yellow", "Reason": "green"}
        icon = phase_icons.get(phase, "-")
        color = phase_colors.get(phase, "white")

        console.print(
            f"  {icon} [{color}][{phase:6s}][/{color}] "
            f"[dim]({elapsed:6.1f}s)[/dim] {message}"
        )

        # WebSocket callback
        if self._ws_callback:
            try:
                self._ws_callback({
                    "type": "agent_event",
                    "agent": agent,
                    "phase": phase,
                    "message": message,
                    "elapsed_seconds": elapsed,
                })
            except Exception:
                pass

    def send_data(self, data_type: str, payload: Any) -> None:
        """Send structured data (architecture, sprints, etc.) to the WebSocket client."""
        if self._ws_callback:
            try:
                self._ws_callback({
                    "type": "state_update",
                    "data_type": data_type,
                    "payload": payload,
                })
            except Exception:
                pass

    def reset(self) -> None:
        self.traces = []
        self._start_time = time.time()

    def save(self, filepath: str) -> None:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        output = {
            "total_traces": len(self.traces),
            "total_duration_seconds": round(time.time() - self._start_time, 2),
            "traces": self.traces,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)


# Single global instance
trace_logger = TraceLogger()
