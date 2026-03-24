"""Pipeline runner — executes the LangGraph pipeline."""

from __future__ import annotations

from app.graph.pipeline import compile_graph
from app.models.state import ProjectState
from app.services.session import get_session, update_session
from app.services.tracing import trace_logger


def run_pipeline_async(session_id: str, specs: str) -> ProjectState:
    """Run the pipeline synchronously (called from a thread)."""
    trace_logger.plan("Pipeline", "Starting multi-agent pipeline")

    state = get_session(session_id)
    if not state:
        raise ValueError(f"Session {session_id} not found")

    app = compile_graph()
    final_state = app.invoke(state)
    final_state["session_id"] = session_id

    update_session(session_id, final_state)

    trace_logger.reason(
        "Pipeline",
        f"Pipeline completed: {len(final_state.get('generated_code', {}))} files, "
        f"{len(final_state.get('errors', []))} errors",
    )

    return final_state
