"""Product Manager Agent — Structures raw specs into a product backlog."""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_main_llm
from app.models.state import ProductBacklog, ProjectState
from app.services.tracing import trace_logger

SYSTEM_PROMPT = """You are a senior product manager for a software project.
You analyze user specifications and produce a structured product backlog.

The application will be a FULL-STACK WEB APPLICATION with:
- Backend: Python 3.11 + FastAPI + SQLAlchemy + SQLite
- Frontend: React + TypeScript + Tailwind CSS
- Testing: pytest

You must return ONLY a valid JSON object with this structure:

{
  "summary": "1-2 sentence product summary",
  "epics": [
    {"name": "Epic name", "goal": "What this epic achieves", "priority": "high/medium/low"}
  ],
  "user_stories": [
    {
      "id": "US-1",
      "title": "Short title",
      "as_a": "type of user",
      "i_want": "capability",
      "so_that": "business value",
      "acceptance_criteria": ["criterion 1", "criterion 2"],
      "priority": "high/medium/low",
      "dependencies": []
    }
  ],
  "non_functional_requirements": ["requirement 1"],
  "assumptions": ["assumption 1"],
  "open_questions": ["question 1"]
}

STRICT RULES:
- Return ONLY valid JSON — no markdown, no fences, no text before or after
- Keep user stories between 5 and 12 (not 30+)
- Each user story maps to ONE specific feature or endpoint
- Acceptance criteria must be concrete and testable
- Do NOT invent scope beyond what the user specified
- Capture ambiguities in "open_questions" instead of guessing
"""


def run_product_manager(state: ProjectState) -> ProjectState:
    """Execute the Product Manager Agent."""
    trace_logger.plan("Product Manager", "Structuring specs into epics and user stories")

    specs = state.get("specs", "")
    if not specs:
        trace_logger.reason("Product Manager", "ERROR - No specifications provided")
        return {**state, "errors": ["No specifications provided"]}

    llm = get_main_llm()

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Here are the specifications to analyze:\n\n{specs}"),
    ]

    trace_logger.act("Product Manager", "Calling LLM to produce the product backlog")
    response = llm.invoke(messages)
    raw = response.content

    try:
        backlog = _parse_backlog_response(raw)
        trace_logger.reason(
            "Product Manager",
            f"Backlog: {len(backlog.get('epics', []))} epics, "
            f"{len(backlog.get('user_stories', []))} stories",
        )
        return {**state, "product_backlog": backlog, "errors": []}
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        trace_logger.reason("Product Manager", f"Backlog parsing failed: {exc}")
        return {**state, "errors": [f"Failed to parse product backlog: {exc}"]}


def _parse_backlog_response(raw: str) -> ProductBacklog:
    json_str = raw
    if "```json" in raw:
        json_str = raw.split("```json", 1)[1].split("```", 1)[0]
    elif "```" in raw:
        json_str = raw.split("```", 1)[1].split("```", 1)[0]

    parsed = json.loads(json_str.strip())
    if not isinstance(parsed, dict):
        raise TypeError("Backlog response must be a JSON object")

    return {
        "summary": str(parsed.get("summary", "")).strip(),
        "epics": parsed.get("epics", []) or [],
        "user_stories": parsed.get("user_stories", []) or [],
        "non_functional_requirements": parsed.get("non_functional_requirements", []) or [],
        "assumptions": parsed.get("assumptions", []) or [],
        "open_questions": parsed.get("open_questions", []) or [],
    }
