"""ProjectState — shared state between all agents in the LangGraph pipeline."""

from __future__ import annotations

from typing import Any, TypedDict


class Architecture(TypedDict, total=False):
    app_name: str
    description: str
    modules: list[dict[str, Any]]
    entities: list[dict[str, Any]]
    pages: list[str]
    tech_stack: dict[str, str]
    constraints: list[str]


class ProductBacklog(TypedDict, total=False):
    summary: str
    epics: list[dict[str, Any]]
    user_stories: list[dict[str, Any]]
    non_functional_requirements: list[str]
    assumptions: list[str]
    open_questions: list[str]


class ProjectState(TypedDict, total=False):
    # Core
    specs: str
    product_backlog: ProductBacklog
    architecture: Architecture
    repo_path: str
    generated_code: dict[str, str]
    errors: list[str]
    mode: str

    # Build
    files_to_generate: list[tuple[str, str]]
    iteration_count: int

    # Sprints
    sprints: list[dict[str, Any]]
    current_sprint_index: int

    # Tests
    test_errors: list[str]

    # API contract (extracted from backend code, consumed by frontend dev)
    api_contract: list[dict[str, str]]

    # GitHub
    github_url: str

    # Session
    session_id: str
