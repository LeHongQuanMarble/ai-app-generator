"""Sprint Planner Agent — Breaks architecture into ordered development sprints."""

from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_main_llm
from app.models.state import ProjectState
from app.services.tracing import trace_logger

SYSTEM_PROMPT = """You are a senior technical lead who plans development sprints.

Given a product backlog and a full technical architecture, you break the work into
ordered sprints. Each sprint must produce a WORKING, RUNNABLE increment of the app.

Return ONLY a valid JSON object:

{
  "sprints": [
    {
      "id": 1,
      "name": "Short sprint name",
      "goal": "What the user can do after this sprint",
      "module_names": ["database", "core", "tasks"],
      "page_names": ["HomePage", "TaskListPage"],
      "entities": ["Task"]
    }
  ]
}

RULES:
- Return ONLY valid JSON — no markdown, no fences
- Sprint 1 MUST include: database setup, core module (main.py), and at least one CRUD feature
- Each sprint builds on previous ones — later sprints can use entities/routes from earlier sprints
- Maximum 4 sprints
- Every module from the architecture must appear in EXACTLY ONE sprint
- Every page from the architecture must appear in EXACTLY ONE sprint
- Every entity must appear in the sprint where its module is
- module_names must match the "name" field of modules in the architecture
- page_names must match the "name" field of pages in the architecture
- Integration files (main.py, App.tsx, api.ts, database.py) are automatically handled — do NOT include "core" or "database" modules in every sprint, only in sprint 1
- Order sprints by dependency: if feature B depends on feature A, A goes in an earlier sprint
- Authentication/authorization should come AFTER the core data models are set up
"""


def run_sprint_planner(state: ProjectState) -> ProjectState:
    """Break the architecture into ordered development sprints."""
    trace_logger.plan("Sprint Planner", "Dividing work into development sprints")

    architecture = state.get("architecture", {})
    backlog = state.get("product_backlog", {})

    if not architecture.get("modules"):
        trace_logger.reason("Sprint Planner", "No modules in architecture — single sprint")
        return {**state, "sprints": [], "current_sprint_index": 0}

    llm = get_main_llm()

    modules_summary = json.dumps(architecture.get("modules", []), indent=2, ensure_ascii=False)
    pages_summary = json.dumps(architecture.get("pages", []), indent=2, ensure_ascii=False)
    entities_summary = json.dumps(architecture.get("entities", []), indent=2, ensure_ascii=False)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=(
            f"Product Backlog Summary:\n{json.dumps(backlog, indent=2, ensure_ascii=False)}\n\n"
            f"Architecture Modules:\n{modules_summary}\n\n"
            f"Pages:\n{pages_summary}\n\n"
            f"Entities:\n{entities_summary}\n\n"
            f"Break this into ordered sprints. Return JSON."
        )),
    ]

    trace_logger.act("Sprint Planner", "Calling LLM to plan sprints")
    response = llm.invoke(messages)

    try:
        result = _parse_response(response.content)
        sprints = result.get("sprints", [])

        # ── Validate entity dependencies ──
        # If sprint N uses an entity (via FK) defined in sprint M>N, pull it into sprint N.
        # This prevents "ModuleNotFoundError: No module named 'app.models.user'" when
        # task_management (sprint 1) references User (sprint 2).
        sprints = _enforce_entity_dependencies(sprints, architecture)

        # Validate: ensure all modules are covered
        arch_modules = {m["name"] for m in architecture.get("modules", [])}
        planned_modules = set()
        for sprint in sprints:
            planned_modules.update(sprint.get("module_names", []))

        missing_modules = arch_modules - planned_modules
        if missing_modules:
            sprints[-1]["module_names"].extend(list(missing_modules))
            trace_logger.reason(
                "Sprint Planner",
                f"Added missing modules {missing_modules} to last sprint",
            )

        # Validate: ensure all pages are covered
        arch_pages = {p["name"] for p in architecture.get("pages", [])}
        planned_pages = set()
        for sprint in sprints:
            planned_pages.update(sprint.get("page_names", []))

        missing_pages = arch_pages - planned_pages
        if missing_pages:
            sprints[-1].setdefault("page_names", []).extend(list(missing_pages))
            trace_logger.reason(
                "Sprint Planner",
                f"Added missing pages {missing_pages} to last sprint",
            )

        for i, sprint in enumerate(sprints):
            trace_logger.reason(
                "Sprint Planner",
                f"Sprint {i + 1}: {sprint.get('name')} — "
                f"modules: {sprint.get('module_names')}, pages: {sprint.get('page_names', [])}",
            )

        # Send sprints to frontend in real-time
        trace_logger.send_data("sprints", sprints)
        return {**state, "sprints": sprints, "current_sprint_index": 0}

    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        trace_logger.reason("Sprint Planner", f"Sprint planning failed: {exc} — falling back to single sprint")
        # Fallback: put everything in one sprint
        all_modules = [m["name"] for m in architecture.get("modules", [])]
        all_pages = [p["name"] for p in architecture.get("pages", [])]
        fallback = [{
            "id": 1,
            "name": "Full Build",
            "goal": "Build the complete application",
            "module_names": all_modules,
            "page_names": all_pages,
        }]
        return {**state, "sprints": fallback, "current_sprint_index": 0}


def _enforce_entity_dependencies(sprints: list[dict], architecture: dict) -> list[dict]:
    """Ensure entities referenced via FK/relationship are available in earlier sprints.

    Problem: Sprint 1 has task_management (Task → FK to User), but user_management
    is in Sprint 2. This causes ModuleNotFoundError at runtime.

    Solution: Build a dependency graph from entity relationships and ForeignKeys.
    If sprint N references an entity from sprint M (M > N), move that entity's
    module into sprint N.
    """
    entities = architecture.get("entities", [])
    modules = architecture.get("modules", [])

    # Build entity → module mapping
    entity_to_module: dict[str, str] = {}
    for module in modules:
        for entity_name in module.get("entities", []):
            entity_to_module[entity_name] = module["name"]
        # Also check if entity is mentioned in module files (e.g., models/user.py → User)
        for fpath in module.get("files", []):
            for entity in entities:
                ename = entity["name"]
                if ename.lower() in fpath.lower() and ename not in entity_to_module:
                    entity_to_module[ename] = module["name"]

    # Build dependency graph: entity A depends on entity B if A has a FK/relationship to B
    entity_deps: dict[str, set[str]] = {}
    for entity in entities:
        ename = entity["name"]
        deps = set()
        # Check relationships
        for rel in entity.get("relationships", []):
            target = rel.get("target", "")
            if target and target != ename:
                deps.add(target)
        # Check FK fields
        for field in entity.get("fields", []):
            fk = field.get("foreign_key", "")
            if fk:
                # "projects.id" → "Project"
                table_name = fk.split(".")[0]
                for e in entities:
                    if e["name"].lower() + "s" == table_name or e["name"].lower() == table_name:
                        deps.add(e["name"])
        entity_deps[ename] = deps

    # Build module → sprint index mapping
    module_to_sprint: dict[str, int] = {}
    for i, sprint in enumerate(sprints):
        for mod_name in sprint.get("module_names", []):
            module_to_sprint[mod_name] = i

    # Check each sprint: if it uses an entity that depends on another entity
    # whose module is in a later sprint, pull that module forward
    moved = []
    for i, sprint in enumerate(sprints):
        sprint_entities = set(sprint.get("entities", []))
        for ename in list(sprint_entities):
            for dep_entity in entity_deps.get(ename, set()):
                dep_module = entity_to_module.get(dep_entity, "")
                if not dep_module:
                    continue
                dep_sprint_idx = module_to_sprint.get(dep_module, -1)
                if dep_sprint_idx > i:
                    # Move the module from later sprint to this sprint
                    sprints[dep_sprint_idx]["module_names"].remove(dep_module)
                    sprint["module_names"].append(dep_module)
                    # Move entity too
                    if dep_entity in sprints[dep_sprint_idx].get("entities", []):
                        sprints[dep_sprint_idx]["entities"].remove(dep_entity)
                    sprint.setdefault("entities", []).append(dep_entity)
                    # Update mapping
                    module_to_sprint[dep_module] = i
                    moved.append(f"{dep_module} (has {dep_entity}) → sprint {i + 1}")

    if moved:
        trace_logger.reason(
            "Sprint Planner",
            f"Moved modules to respect entity dependencies: {', '.join(moved)}",
        )

    return sprints


def _parse_response(raw: str) -> dict:
    json_str = raw
    if "```json" in raw:
        json_str = raw.split("```json", 1)[1].split("```", 1)[0]
    elif "```" in raw:
        json_str = raw.split("```", 1)[1].split("```", 1)[0]

    parsed = json.loads(json_str.strip())
    if not isinstance(parsed, dict):
        raise TypeError("Sprint plan must be a JSON object")
    return parsed
