"""Architect Agent — Analyzes specs and designs the full technical architecture.

Combines the Product Manager and Architect roles into a single agent:
- Extracts epics and user stories from raw specifications
- Designs the complete technical architecture with file specs
"""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_main_llm
from app.models.state import ProjectState
from app.services.tracing import trace_logger

SYSTEM_PROMPT = """You are a senior software architect and product analyst. You analyze user
specifications and design the complete technical architecture for a full-stack web application.

You perform TWO jobs in ONE step:
1. PRODUCT ANALYSIS: Extract epics and user stories from the specs
2. ARCHITECTURE DESIGN: Design the full technical architecture

FIXED TECH STACK:
- Backend: Python 3.11 + FastAPI + SQLAlchemy ORM + SQLite
- Frontend: React + TypeScript + Tailwind CSS + Vite
- The backend serves a REST API, the frontend is a separate SPA

You must return ONLY a valid JSON object with this structure:

{
  "app_name": "my-app-name",
  "description": "Short app description",
  "product_backlog": {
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
        "priority": "high/medium/low"
      }
    ]
  },
  "tech_stack": {
    "backend": "python",
    "framework": "fastapi",
    "database": "sqlite",
    "orm": "sqlalchemy",
    "frontend": "react",
    "styling": "tailwindcss",
    "bundler": "vite"
  },
  "entities": [
    {
      "name": "Task",
      "fields": [
        {"name": "id", "type": "int", "primary_key": true},
        {"name": "title", "type": "str", "nullable": false, "max_length": 200},
        {"name": "status", "type": "str", "default": "pending", "allowed_values": ["pending", "in_progress", "done"]}
      ],
      "relationships": [
        {"target": "Project", "type": "many-to-one", "back_populates": "tasks"}
      ]
    }
  ],
  "modules": [
    {
      "name": "task_management",
      "description": "Full CRUD for tasks with filtering and status management",
      "files": ["backend/app/routes/tasks.py", "backend/app/models/task.py", "backend/app/services/tasks.py"],
      "endpoints": [
        {
          "method": "GET",
          "path": "/api/tasks",
          "description": "List all tasks, optionally filtered by status or project_id",
          "query_params": ["status", "project_id"],
          "response": "List[TaskResponse]"
        },
        {
          "method": "POST",
          "path": "/api/tasks",
          "description": "Create a new task with title, description, priority, and project assignment",
          "request_body": "TaskCreate(title: str, description: str, priority: str, project_id: int)",
          "response": "TaskResponse",
          "validation": ["title must be non-empty", "priority must be low/medium/high", "project_id must exist"]
        },
        {
          "method": "PUT",
          "path": "/api/tasks/{id}",
          "description": "Update an existing task's fields",
          "request_body": "TaskUpdate(title?: str, description?: str, status?: str, priority?: str)",
          "response": "TaskResponse",
          "validation": ["task must exist (404 if not)", "status must be pending/in_progress/done"]
        },
        {
          "method": "DELETE",
          "path": "/api/tasks/{id}",
          "description": "Delete a task by ID",
          "response": "204 No Content",
          "validation": ["task must exist (404 if not)"]
        }
      ],
      "file_specs": {
        "backend/app/models/task.py": {
          "purpose": "SQLAlchemy model for the Task entity",
          "contains": [
            "class Task(Base) with __tablename__ = 'tasks'",
            "Columns: id (Integer, PK, autoincrement), title (String(200), not null), description (Text, nullable), status (String(20), default 'pending'), priority (String(10), default 'medium'), created_at (DateTime, default utcnow), project_id (Integer, ForeignKey to projects.id, nullable)",
            "Relationship: project = relationship('Project', back_populates='tasks')"
          ]
        },
        "backend/app/routes/tasks.py": {
          "purpose": "FastAPI router with CRUD endpoints for tasks",
          "contains": [
            "Pydantic schemas: TaskCreate, TaskUpdate, TaskResponse",
            "GET / — list tasks with optional query param filters (status, project_id)",
            "POST / — create task, validate project_id exists, return 201",
            "GET /{task_id} — get single task or 404",
            "PUT /{task_id} — partial update, return updated task or 404",
            "DELETE /{task_id} — delete task or 404, return 204"
          ]
        },
        "backend/app/services/tasks.py": {
          "purpose": "Business logic layer for task operations",
          "contains": [
            "get_tasks(db, status?, project_id?) — query with filters",
            "get_task(db, task_id) — single task or None",
            "create_task(db, data: TaskCreate) — validate + create + commit",
            "update_task(db, task_id, data: TaskUpdate) — partial update",
            "delete_task(db, task_id) — delete or raise"
          ]
        }
      }
    }
  ],
  "pages": [
    {
      "name": "TaskListPage",
      "route": "/tasks",
      "description": "Displays all tasks in a table/card layout with status badges, filter by status dropdown, link to create new task",
      "api_calls": ["GET /api/tasks"],
      "components_needed": ["TaskCard or table row", "StatusBadge", "FilterDropdown"],
      "state": ["tasks: Task[]", "loading: boolean", "filterStatus: string"]
    },
    {
      "name": "TaskFormPage",
      "route": "/tasks/new",
      "description": "Form to create a new task with fields: title, description, priority selector, project selector dropdown",
      "api_calls": ["POST /api/tasks", "GET /api/projects (for dropdown)"],
      "components_needed": ["Form inputs", "Select dropdown", "Submit button"],
      "state": ["formData: TaskCreate", "projects: Project[]", "loading: boolean", "error: string"]
    }
  ],
  "constraints": ["Must support CORS", "Must include error handling"]
}

RULES:
- Return ONLY valid JSON — no markdown, no fences
- Backend files go under: backend/app/ (routes/, models/, services/)
- Frontend files go under: frontend/src/ (components/, pages/, services/)
- Always include a main.py for FastAPI app entry point
- Always include a database.py for DB setup
- Keep the architecture simple and practical
- app_name must be lowercase with hyphens (e.g., "task-manager")
- Keep user stories between 5 and 12 (not 30+)
- Each user story maps to ONE specific feature
- Do NOT invent scope beyond what the user specified

CRITICAL — FILE SPECS:
- EVERY module MUST have a "file_specs" object that maps each file path to its detailed specification
- file_specs must describe EXACTLY what classes, functions, columns, schemas, and logic each file contains
- Be SPECIFIC: list actual column names/types, actual function signatures, actual validation rules
- The developers will use these specs as their blueprint — if you're vague, they'll guess wrong

CRITICAL — PAGE SPECS:
- EVERY page MUST have: api_calls (which endpoints it uses), components_needed, and state (React state variables)
- This tells the frontend developer EXACTLY what to build, not just "a page for tasks"

CRITICAL — ENTITY FIELDS:
- EVERY entity field MUST have: name, type, and constraints (nullable, max_length, default, allowed_values, foreign_key)
- Relationships MUST specify: target entity, type (one-to-many, many-to-one), and back_populates field name
"""


def run_architect(state: ProjectState) -> ProjectState:
    """Execute the Architect Agent (combined Product Manager + Architect)."""
    trace_logger.plan("Architect", "Analyzing specs and designing technical architecture")

    specs = state.get("specs", "")

    if not specs:
        trace_logger.reason("Architect", "ERROR - No specifications provided")
        return {**state, "errors": state.get("errors", []) + ["No specifications provided"]}

    llm = get_main_llm()

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Here are the user specifications:\n\n{specs}"),
    ]

    trace_logger.act("Architect", "Calling LLM to produce product backlog + architecture")
    response = llm.invoke(messages)
    raw = response.content

    try:
        architecture = _parse_architecture(raw)
        _enforce_structure(architecture)

        # Extract product_backlog from the architecture response
        product_backlog = architecture.pop("product_backlog", {})
        if not product_backlog:
            # Fallback: create minimal backlog from architecture info
            product_backlog = {
                "summary": architecture.get("description", ""),
                "epics": [],
                "user_stories": [],
                "non_functional_requirements": [],
                "assumptions": [],
                "open_questions": [],
            }

        modules = architecture.get("modules", [])
        entities = architecture.get("entities", [])
        pages = architecture.get("pages", [])

        # Log detailed info
        file_spec_count = sum(len(m.get("file_specs", {})) for m in modules)
        story_count = len(product_backlog.get("user_stories", []))
        trace_logger.reason(
            "Architect",
            f"Architecture: {architecture.get('app_name')}, "
            f"{len(modules)} modules, {len(entities)} entities, "
            f"{len(pages)} pages, {file_spec_count} file specs, "
            f"{story_count} user stories",
        )
        # Send architecture + backlog to frontend in real-time
        trace_logger.send_data("architecture", architecture)
        trace_logger.send_data("product_backlog", product_backlog)
        return {**state, "architecture": architecture, "product_backlog": product_backlog, "errors": []}
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        trace_logger.reason("Architect", f"Architecture parsing failed: {exc}")
        return {**state, "errors": state.get("errors", []) + [f"Failed to parse architecture: {exc}"]}


def _parse_architecture(raw: str) -> dict:
    json_str = raw
    if "```json" in raw:
        json_str = raw.split("```json", 1)[1].split("```", 1)[0]
    elif "```" in raw:
        json_str = raw.split("```", 1)[1].split("```", 1)[0]

    parsed = json.loads(json_str.strip())
    if not isinstance(parsed, dict):
        raise TypeError("Architecture response must be a JSON object")
    return parsed


def _enforce_structure(arch: dict) -> None:
    """Ensure the architecture has required fields with sensible defaults."""
    arch.setdefault("app_name", "web-app")
    arch.setdefault("description", "Generated web application")
    arch.setdefault("tech_stack", {
        "backend": "python",
        "framework": "fastapi",
        "database": "sqlite",
        "orm": "sqlalchemy",
        "frontend": "react",
        "styling": "tailwindcss",
        "bundler": "vite",
    })
    arch.setdefault("entities", [])
    arch.setdefault("modules", [])
    arch.setdefault("pages", [])
    arch.setdefault("constraints", [])

    # Ensure core backend files exist in some module
    core_files = {"backend/app/main.py", "backend/app/database.py"}
    existing_files = set()
    for module in arch["modules"]:
        module.setdefault("file_specs", {})
        for f in module.get("files", []):
            existing_files.add(f)

    missing = core_files - existing_files
    if missing:
        arch["modules"].append({
            "name": "core",
            "description": "Core application setup (FastAPI app, database engine, CORS)",
            "files": list(missing),
            "endpoints": [],
            "file_specs": {
                "backend/app/main.py": {
                    "purpose": "FastAPI application entry point",
                    "contains": [
                        "application = FastAPI() (NOT app = FastAPI())",
                        "CORSMiddleware with allow_origins=['*']",
                        "Include all routers with their prefixes",
                        "Import all models before Base.metadata.create_all()",
                    ],
                },
                "backend/app/database.py": {
                    "purpose": "Database configuration and session management",
                    "contains": [
                        "engine = create_engine('sqlite:///./app.db')",
                        "SessionLocal = sessionmaker(bind=engine)",
                        "Base = declarative_base()",
                        "def get_db() dependency that yields SessionLocal",
                    ],
                },
            },
        })

    # Ensure every entity has proper field definitions
    for entity in arch["entities"]:
        entity.setdefault("relationships", [])
        for field in entity.get("fields", []):
            field.setdefault("nullable", True)
