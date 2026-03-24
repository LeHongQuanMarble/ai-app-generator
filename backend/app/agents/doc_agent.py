"""Documentation Agent — Generates README + C4 architecture documentation.

Produces:
1. README.md — project presentation + deployment guide
2. docs/architecture/c4-context.md    — C4 Level 1: System Context diagram
3. docs/architecture/c4-containers.md — C4 Level 2: Container diagram
4. docs/architecture/c4-components.md — C4 Level 3: Component diagram
5. docs/architecture/technical.md     — Technical descriptive documentation
"""

from __future__ import annotations

import os
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_main_llm
from app.models.state import ProjectState
from app.services.tracing import trace_logger


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def run_doc_agent(state: ProjectState) -> ProjectState:
    """Generate all documentation from the project state and generated code."""
    trace_logger.plan("Doc Agent", "Generating project documentation (README + C4 architecture)")

    repo_path = state.get("repo_path", "")
    architecture = state.get("architecture", {})
    generated_code = dict(state.get("generated_code", {}))
    product_backlog = state.get("product_backlog", {})
    sprints = state.get("sprints", [])

    if not repo_path or not generated_code:
        trace_logger.reason("Doc Agent", "No code generated — skipping documentation")
        return state

    app_name = architecture.get("app_name", "Web App")
    description = architecture.get("description", "Generated web application")
    modules = architecture.get("modules", [])
    entities = architecture.get("entities", [])
    pages = architecture.get("pages", [])
    tech_stack = architecture.get("tech_stack", {})

    has_backend = any(f.startswith("backend/") for f in generated_code)
    has_frontend = any(f.startswith("frontend/") for f in generated_code)

    # Analyze generated code structure
    code_analysis = _analyze_code(generated_code)

    # Ask LLM to generate rich descriptions for endpoints, modules, and architecture
    trace_logger.act("Doc Agent", "Asking LLM to enrich documentation with descriptions")
    enrichments = _enrich_with_llm(app_name, description, modules, code_analysis, generated_code)
    code_analysis["enrichments"] = enrichments

    # 1. Generate README.md
    readme = _generate_readme(
        app_name, description, modules, entities, pages,
        tech_stack, sprints, has_backend, has_frontend, code_analysis, product_backlog,
    )
    generated_code["README.md"] = readme
    _write_file(repo_path, "README.md", readme)
    trace_logger.act("Doc Agent", "Generated README.md")

    # 2. C4 Context Diagram (Level 1)
    c4_context = _generate_c4_context(app_name, description, modules, code_analysis)
    generated_code["docs/architecture/c4-context.md"] = c4_context
    _write_file(repo_path, "docs/architecture/c4-context.md", c4_context)
    trace_logger.act("Doc Agent", "Generated C4 Context diagram")

    # 3. C4 Container Diagram (Level 2)
    c4_containers = _generate_c4_containers(
        app_name, description, tech_stack, has_backend, has_frontend, code_analysis,
    )
    generated_code["docs/architecture/c4-containers.md"] = c4_containers
    _write_file(repo_path, "docs/architecture/c4-containers.md", c4_containers)
    trace_logger.act("Doc Agent", "Generated C4 Container diagram")

    # 4. C4 Component Diagram (Level 3)
    c4_components = _generate_c4_components(
        app_name, modules, entities, code_analysis,
    )
    generated_code["docs/architecture/c4-components.md"] = c4_components
    _write_file(repo_path, "docs/architecture/c4-components.md", c4_components)
    trace_logger.act("Doc Agent", "Generated C4 Component diagram")

    # 5. Technical Documentation
    technical = _generate_technical_doc(
        app_name, description, modules, entities, pages,
        tech_stack, code_analysis, product_backlog, sprints,
    )
    generated_code["docs/architecture/technical.md"] = technical
    _write_file(repo_path, "docs/architecture/technical.md", technical)
    trace_logger.act("Doc Agent", "Generated technical documentation")

    trace_logger.reason("Doc Agent", "All documentation generated (5 files)")
    return {**state, "generated_code": generated_code}


# ---------------------------------------------------------------------------
# LLM enrichment
# ---------------------------------------------------------------------------

def _enrich_with_llm(
    app_name: str,
    description: str,
    modules: list,
    analysis: dict,
    generated_code: dict[str, str],
) -> dict:
    """Ask LLM to generate rich descriptions for documentation.

    Returns a dict with:
    - "project_summary": A 2-3 sentence engaging project description
    - "endpoint_descriptions": {"/api/auth/register POST": "description", ...}
    - "module_descriptions": {"auth": "description", ...}
    - "architecture_rationale": Why this architecture was chosen
    - "getting_started_tips": Tips for developers working on this project
    """
    import json

    llm = get_main_llm()

    # Build a compact summary of the code for the LLM
    endpoint_list = []
    for ep in analysis.get("api_endpoints", []):
        endpoint_list.append(f"{ep['method']} {ep['path']} (module: {ep['module']})")

    model_list = []
    for model in analysis.get("models", []):
        cols = ", ".join(c["name"] for c in model.get("columns", [])[:6])
        model_list.append(f"{model['name']}: {cols}")

    page_list = [p["name"] for p in analysis.get("frontend_pages", [])]

    # Include key source files (truncated) for context
    key_files_summary = ""
    for filepath in ["backend/app/main.py", "frontend/src/services/api.ts", "frontend/src/App.tsx"]:
        code = generated_code.get(filepath, "")
        if code:
            key_files_summary += f"\n--- {filepath} (first 80 lines) ---\n"
            key_files_summary += "\n".join(code.split("\n")[:80]) + "\n"

    prompt = f"""You are a senior technical writer. Analyze this web application and produce enriched descriptions for its documentation.

APPLICATION: {app_name}
DESCRIPTION: {description}

MODULES: {json.dumps([{"name": m.get("name"), "description": m.get("description", "")} for m in modules], indent=2)}

API ENDPOINTS:
{chr(10).join(endpoint_list) if endpoint_list else "None"}

DATA MODELS:
{chr(10).join(model_list) if model_list else "None"}

FRONTEND PAGES: {", ".join(page_list) if page_list else "None"}

KEY SOURCE FILES:
{key_files_summary}

Return ONLY a valid JSON object with these keys:
{{
  "project_summary": "2-3 engaging sentences describing the project's purpose and value",
  "endpoint_descriptions": {{"METHOD /path": "What this endpoint does in one sentence"}},
  "module_descriptions": {{"module_name": "Rich 1-2 sentence description of this module"}},
  "architecture_rationale": "2-3 sentences on why this architecture is a good fit",
  "getting_started_tips": ["tip1", "tip2", "tip3"]
}}

RULES:
- Be specific to THIS application, not generic
- Endpoint descriptions should explain the business purpose, not just "handles POST request"
- Module descriptions should explain the feature from a user perspective
- Return ONLY JSON, no markdown fences, no explanation"""

    try:
        messages = [
            SystemMessage(content="You are a technical writer. Return only valid JSON."),
            HumanMessage(content=prompt),
        ]
        response = llm.invoke(messages)
        raw = response.content.strip()

        # Clean markdown fences if present
        if "```" in raw:
            raw = raw.split("```json", 1)[-1].split("```", 1)[0] if "```json" in raw else raw.split("```", 1)[1].split("```", 1)[0]

        enrichments = json.loads(raw.strip())
        trace_logger.act("Doc Agent", f"LLM enrichment received: {len(enrichments)} sections")
        return enrichments

    except Exception as e:
        trace_logger.reason("Doc Agent", f"LLM enrichment failed ({e}), using defaults")
        return {
            "project_summary": description,
            "endpoint_descriptions": {},
            "module_descriptions": {},
            "architecture_rationale": "",
            "getting_started_tips": [],
        }


# ---------------------------------------------------------------------------
# Code analysis
# ---------------------------------------------------------------------------

def _analyze_code(generated_code: dict[str, str]) -> dict:
    """Analyze the generated code to extract structural information."""
    analysis: dict = {
        "backend_routes": [],
        "models": [],
        "api_endpoints": [],
        "frontend_pages": [],
        "frontend_components": [],
        "services": [],
        "total_backend_files": 0,
        "total_frontend_files": 0,
    }

    for filepath, code in generated_code.items():
        if filepath.startswith("backend/") and filepath.endswith(".py"):
            analysis["total_backend_files"] += 1

            # Extract routes
            if "/routes/" in filepath:
                module_name = os.path.basename(filepath).replace(".py", "")
                endpoints = []
                for m in re.finditer(
                    r'@router\.(get|post|put|patch|delete)\(\s*["\']([^"\']+)["\']',
                    code,
                ):
                    endpoints.append({"method": m.group(1).upper(), "path": m.group(2)})
                analysis["backend_routes"].append({
                    "module": module_name,
                    "file": filepath,
                    "endpoints": endpoints,
                })

            # Extract models
            if "/models/" in filepath and "__init__" not in filepath:
                for m in re.finditer(r'class\s+(\w+)\(.*?Base.*?\):', code):
                    columns = []
                    # Find Column definitions after the class
                    class_pos = m.end()
                    class_block = code[class_pos:class_pos + 2000]
                    for col_match in re.finditer(
                        r'(\w+)\s*(?::\s*Mapped\[.*?\]\s*)?=\s*(?:mapped_column|Column)\((\w+)',
                        class_block,
                    ):
                        columns.append({
                            "name": col_match.group(1),
                            "type": col_match.group(2),
                        })
                    analysis["models"].append({
                        "name": m.group(1),
                        "file": filepath,
                        "columns": columns,
                    })

            # Extract services
            if "/services/" in filepath and "__init__" not in filepath:
                service_name = os.path.basename(filepath).replace(".py", "")
                functions = []
                for m in re.finditer(r'(?:async\s+)?def\s+(\w+)\(', code):
                    if not m.group(1).startswith("_"):
                        functions.append(m.group(1))
                analysis["services"].append({
                    "name": service_name,
                    "file": filepath,
                    "functions": functions,
                })

        elif filepath.startswith("frontend/") and filepath.endswith((".tsx", ".ts")):
            analysis["total_frontend_files"] += 1

            if "/pages/" in filepath:
                page_name = os.path.basename(filepath).replace(".tsx", "")
                analysis["frontend_pages"].append({"name": page_name, "file": filepath})

            elif "/components/" in filepath:
                comp_name = os.path.basename(filepath).replace(".tsx", "")
                analysis["frontend_components"].append({"name": comp_name, "file": filepath})

    # Extract API endpoints with prefixes from main.py
    main_code = generated_code.get("backend/app/main.py", "")
    if main_code:
        for m in re.finditer(
            r'include_router\([^,]+,\s*prefix\s*=\s*["\']([^"\']+)["\']',
            main_code,
        ):
            prefix = m.group(1)
            # Match prefix to route module
            for route in analysis["backend_routes"]:
                if route["module"] in m.group(0).lower():
                    for ep in route["endpoints"]:
                        analysis["api_endpoints"].append({
                            "method": ep["method"],
                            "path": prefix + ep["path"],
                            "module": route["module"],
                        })

    return analysis


# ---------------------------------------------------------------------------
# 1. README.md
# ---------------------------------------------------------------------------

def _generate_readme(
    app_name: str,
    description: str,
    modules: list,
    entities: list,
    pages: list,
    tech_stack: dict,
    sprints: list,
    has_backend: bool,
    has_frontend: bool,
    analysis: dict,
    product_backlog: dict,
) -> str:
    """Generate a comprehensive README.md."""
    enrichments = analysis.get("enrichments", {})
    lines: list[str] = []

    # Header — use LLM-enriched summary if available
    lines.append(f"# {app_name}\n")
    project_summary = enrichments.get("project_summary", description)
    lines.append(f"{project_summary}\n")

    # Features
    if product_backlog.get("epics"):
        lines.append("## Features\n")
        for epic in product_backlog["epics"]:
            epic_name = epic.get("name", epic.get("title", "Feature"))
            lines.append(f"- **{epic_name}**")
            for story in epic.get("user_stories", epic.get("stories", [])):
                story_name = story if isinstance(story, str) else story.get("name", story.get("title", ""))
                if story_name:
                    lines.append(f"  - {story_name}")
        lines.append("")
    elif modules:
        lines.append("## Features\n")
        module_descs = enrichments.get("module_descriptions", {})
        for mod in modules:
            mod_name = mod.get("name", "Module")
            mod_desc = module_descs.get(mod_name, mod.get("description", ""))
            lines.append(f"- **{mod_name}**: {mod_desc}")
        lines.append("")

    # Tech Stack
    lines.append("## Tech Stack\n")
    lines.append("| Layer | Technology |")
    lines.append("|-------|-----------|")
    if has_backend:
        lines.append(f"| Backend | {tech_stack.get('backend', 'FastAPI + SQLAlchemy')} |")
        lines.append(f"| Database | {tech_stack.get('database', 'SQLite')} |")
    if has_frontend:
        lines.append(f"| Frontend | {tech_stack.get('frontend', 'React + TypeScript')} |")
        lines.append(f"| Styling | {tech_stack.get('styling', 'Tailwind CSS')} |")
    lines.append("")

    # Architecture overview
    lines.append("## Architecture\n")
    lines.append("This project follows a clean architecture pattern:\n")
    lines.append("```")
    if has_backend:
        lines.append("backend/")
        lines.append("  app/")
        lines.append("    models/      # SQLAlchemy database models")
        lines.append("    schemas/     # Pydantic validation schemas")
        lines.append("    routes/      # FastAPI route handlers")
        lines.append("    services/    # Business logic layer")
        lines.append("    database.py  # Database configuration")
        lines.append("    main.py      # Application entry point")
    if has_frontend:
        lines.append("frontend/")
        lines.append("  src/")
        lines.append("    pages/       # Page components (routes)")
        lines.append("    components/  # Reusable UI components")
        lines.append("    services/    # API client (axios)")
        lines.append("    App.tsx      # Main app with routing")
    lines.append("```\n")

    # API Endpoints — enriched with LLM descriptions
    ep_descs = enrichments.get("endpoint_descriptions", {})
    if analysis["api_endpoints"]:
        lines.append("## API Endpoints\n")
        lines.append("| Method | Path | Description |")
        lines.append("|--------|------|-------------|")
        for ep in analysis["api_endpoints"]:
            ep_key = f"{ep['method']} {ep['path']}"
            ep_desc = ep_descs.get(ep_key, ep["module"])
            lines.append(f"| `{ep['method']}` | `{ep['path']}` | {ep_desc} |")
        lines.append("")

    # Data Models
    if analysis["models"]:
        lines.append("## Data Models\n")
        for model in analysis["models"]:
            cols = ", ".join(f"`{c['name']}`" for c in model["columns"][:8])
            lines.append(f"- **{model['name']}**: {cols}")
        lines.append("")

    # Pages
    if analysis["frontend_pages"]:
        lines.append("## Pages\n")
        for page in analysis["frontend_pages"]:
            lines.append(f"- `{page['name']}`")
        lines.append("")

    # Setup - Prerequisites
    lines.append("## Getting Started\n")
    lines.append("### Prerequisites\n")
    if has_backend:
        lines.append("- Python 3.11+")
    if has_frontend:
        lines.append("- Node.js 18+")
    lines.append("")

    # Setup - Backend
    if has_backend:
        lines.append("### Backend Setup\n")
        lines.append("```bash")
        lines.append("cd backend")
        lines.append("python -m venv venv")
        lines.append("source venv/bin/activate  # Windows: venv\\Scripts\\activate")
        lines.append("pip install -r requirements.txt")
        lines.append("uvicorn app.main:application --reload --port 8000")
        lines.append("```\n")
        lines.append("The API will be available at `http://localhost:8000`")
        lines.append("API docs: `http://localhost:8000/docs`\n")

    # Setup - Frontend
    if has_frontend:
        lines.append("### Frontend Setup\n")
        lines.append("```bash")
        lines.append("cd frontend")
        lines.append("npm install")
        lines.append("npm run dev")
        lines.append("```\n")
        lines.append("The app will be available at `http://localhost:5173`\n")

    # Docker deployment
    lines.append("### Docker Deployment\n")
    lines.append("```bash")
    lines.append("docker-compose up --build")
    lines.append("```\n")
    if has_frontend:
        lines.append("- Frontend: `http://localhost:80`")
    if has_backend:
        lines.append("- Backend API: `http://localhost:8000`")
    lines.append("")

    # Architecture rationale (LLM-enriched)
    rationale = enrichments.get("architecture_rationale", "")
    if rationale:
        lines.append("## Architecture Rationale\n")
        lines.append(f"{rationale}\n")

    # Developer tips (LLM-enriched)
    tips = enrichments.get("getting_started_tips", [])
    if tips:
        lines.append("## Developer Tips\n")
        for tip in tips:
            lines.append(f"- {tip}")
        lines.append("")

    # Documentation links
    lines.append("## Documentation\n")
    lines.append("- [C4 Context Diagram](docs/architecture/c4-context.md)")
    lines.append("- [C4 Container Diagram](docs/architecture/c4-containers.md)")
    lines.append("- [C4 Component Diagram](docs/architecture/c4-components.md)")
    lines.append("- [Technical Documentation](docs/architecture/technical.md)")
    lines.append("")

    # Footer
    lines.append("---\n")
    lines.append("*Generated by Multi-Agent System*")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 2. C4 Context Diagram (Level 1)
# ---------------------------------------------------------------------------

def _generate_c4_context(
    app_name: str,
    description: str,
    modules: list,
    analysis: dict,
) -> str:
    """Generate C4 Level 1 — System Context diagram."""
    lines: list[str] = []

    lines.append(f"# C4 Context Diagram — {app_name}\n")
    lines.append("**Level 1**: Shows the system in its environment — who uses it and what it interacts with.\n")

    # Build the Mermaid diagram
    lines.append("```mermaid")
    lines.append("C4Context")
    lines.append(f'  title System Context Diagram — {app_name}')
    lines.append("")

    # User
    lines.append(f'  Person(user, "User", "End user who interacts with {app_name}")')
    lines.append("")

    # The system itself
    safe_desc = description.replace('"', "'")[:100]
    lines.append(f'  System(app, "{app_name}", "{safe_desc}")')
    lines.append("")

    # External systems
    has_auth = any("auth" in m.get("name", "").lower() for m in modules)
    if has_auth:
        lines.append(f'  System_Ext(email, "Email Service", "Sends notification emails")')

    lines.append(f'  SystemDb(db, "Database", "SQLite — stores application data")')
    lines.append("")

    # Relationships
    lines.append(f'  Rel(user, app, "Uses", "HTTPS")')
    lines.append(f'  Rel(app, db, "Reads/Writes", "SQL")')
    if has_auth:
        lines.append(f'  Rel(app, email, "Sends emails", "SMTP")')

    lines.append("```\n")

    # Description
    lines.append("## Description\n")
    lines.append(f"**{app_name}** is a web application that provides the following capabilities:\n")
    for mod in modules:
        mod_name = mod.get("name", "Module")
        mod_desc = mod.get("description", "")
        lines.append(f"- **{mod_name}**: {mod_desc}")
    lines.append("")

    lines.append("## Actors\n")
    lines.append("| Actor | Description |")
    lines.append("|-------|-----------|")
    lines.append(f"| User | Primary user interacting with {app_name} through a web browser |")
    lines.append("")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 3. C4 Container Diagram (Level 2)
# ---------------------------------------------------------------------------

def _generate_c4_containers(
    app_name: str,
    description: str,
    tech_stack: dict,
    has_backend: bool,
    has_frontend: bool,
    analysis: dict,
) -> str:
    """Generate C4 Level 2 — Container diagram."""
    lines: list[str] = []

    lines.append(f"# C4 Container Diagram — {app_name}\n")
    lines.append("**Level 2**: Zooms into the system to show the high-level technical building blocks.\n")

    lines.append("```mermaid")
    lines.append("C4Container")
    lines.append(f'  title Container Diagram — {app_name}')
    lines.append("")

    # User
    lines.append(f'  Person(user, "User", "End user")')
    lines.append("")

    # System boundary
    lines.append(f'  System_Boundary(system, "{app_name}") {{')

    if has_frontend:
        fe_tech = tech_stack.get("frontend", "React + TypeScript")
        lines.append(f'    Container(frontend, "Frontend SPA", "{fe_tech}", "Single-page application with routing and UI components")')

    if has_backend:
        be_tech = tech_stack.get("backend", "FastAPI + Python")
        lines.append(f'    Container(api, "API Server", "{be_tech}", "Handles business logic and REST API endpoints")')

    lines.append("  }")
    lines.append("")

    # External
    db_tech = tech_stack.get("database", "SQLite")
    lines.append(f'  ContainerDb(db, "Database", "{db_tech}", "Stores application data")')
    lines.append("")

    # Relationships
    if has_frontend:
        lines.append(f'  Rel(user, frontend, "Visits", "HTTPS")')
    if has_frontend and has_backend:
        lines.append(f'  Rel(frontend, api, "Makes API calls", "JSON/HTTPS")')
    elif has_backend:
        lines.append(f'  Rel(user, api, "Makes API calls", "JSON/HTTPS")')
    if has_backend:
        lines.append(f'  Rel(api, db, "Reads/Writes", "SQLAlchemy ORM")')

    lines.append("```\n")

    # Container details
    lines.append("## Container Details\n")

    if has_frontend:
        lines.append(f"### Frontend SPA\n")
        lines.append(f"- **Technology**: {tech_stack.get('frontend', 'React 18 + TypeScript')}")
        lines.append(f"- **Styling**: {tech_stack.get('styling', 'Tailwind CSS')}")
        lines.append(f"- **Build tool**: Vite")
        lines.append(f"- **Routing**: React Router v6")
        lines.append(f"- **HTTP Client**: Axios")
        lines.append(f"- **Pages**: {len(analysis['frontend_pages'])}")
        lines.append(f"- **Components**: {len(analysis['frontend_components'])}")
        lines.append("")

    if has_backend:
        lines.append(f"### API Server\n")
        lines.append(f"- **Technology**: {tech_stack.get('backend', 'FastAPI + Python')}")
        lines.append(f"- **ORM**: SQLAlchemy")
        lines.append(f"- **Validation**: Pydantic")
        lines.append(f"- **Endpoints**: {len(analysis['api_endpoints'])}")
        lines.append(f"- **Route modules**: {len(analysis['backend_routes'])}")
        lines.append("")

    lines.append(f"### Database\n")
    lines.append(f"- **Technology**: {db_tech}")
    lines.append(f"- **Tables**: {len(analysis['models'])}")
    if analysis["models"]:
        lines.append(f"- **Entities**: {', '.join(m['name'] for m in analysis['models'])}")
    lines.append("")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 4. C4 Component Diagram (Level 3)
# ---------------------------------------------------------------------------

def _generate_c4_components(
    app_name: str,
    modules: list,
    entities: list,
    analysis: dict,
) -> str:
    """Generate C4 Level 3 — Component diagram for the API server."""
    lines: list[str] = []

    lines.append(f"# C4 Component Diagram — {app_name} API\n")
    lines.append("**Level 3**: Zooms into the API Server container to show its internal components.\n")

    lines.append("```mermaid")
    lines.append("C4Component")
    lines.append(f'  title Component Diagram — {app_name} API Server')
    lines.append("")

    # Frontend as external
    lines.append(f'  Container(frontend, "Frontend SPA", "React", "Web application")')
    lines.append("")

    # API boundary
    lines.append(f'  Container_Boundary(api, "API Server") {{')

    # Route components
    for route in analysis["backend_routes"]:
        mod = route["module"]
        ep_count = len(route["endpoints"])
        safe_name = mod.replace("_", " ").title()
        lines.append(f'    Component(route_{mod}, "{safe_name} Routes", "FastAPI Router", "Handles {ep_count} endpoint(s)")')

    # Service components
    for svc in analysis["services"]:
        svc_name = svc["name"]
        func_count = len(svc["functions"])
        safe_name = svc_name.replace("_", " ").title()
        lines.append(f'    Component(svc_{svc_name}, "{safe_name} Service", "Python", "Business logic — {func_count} function(s)")')

    # Models
    if analysis["models"]:
        model_names = ", ".join(m["name"] for m in analysis["models"][:5])
        lines.append(f'    Component(models, "Data Models", "SQLAlchemy", "ORM models: {model_names}")')

    lines.append("  }")
    lines.append("")

    # Database
    lines.append(f'  ContainerDb(db, "Database", "SQLite")')
    lines.append("")

    # Relationships
    lines.append(f'  Rel(frontend, route_{analysis["backend_routes"][0]["module"] if analysis["backend_routes"] else "api"}, "API calls", "JSON")')

    # Routes → Services
    for route in analysis["backend_routes"]:
        mod = route["module"]
        matching_svc = next((s for s in analysis["services"] if s["name"] == mod), None)
        if matching_svc:
            lines.append(f'  Rel(route_{mod}, svc_{mod}, "Calls")')

    # Services → Models
    for svc in analysis["services"]:
        lines.append(f'  Rel(svc_{svc["name"]}, models, "Uses")')

    # Models → DB
    lines.append(f'  Rel(models, db, "Reads/Writes", "SQL")')

    lines.append("```\n")

    # Component details
    lines.append("## Route Components\n")
    lines.append("| Module | Endpoints | Methods |")
    lines.append("|--------|-----------|---------|")
    for route in analysis["backend_routes"]:
        methods = ", ".join(sorted(set(ep["method"] for ep in route["endpoints"])))
        lines.append(f"| {route['module']} | {len(route['endpoints'])} | {methods} |")
    lines.append("")

    if analysis["services"]:
        lines.append("## Service Components\n")
        lines.append("| Service | Functions |")
        lines.append("|---------|-----------|")
        for svc in analysis["services"]:
            funcs = ", ".join(f"`{f}`" for f in svc["functions"][:6])
            lines.append(f"| {svc['name']} | {funcs} |")
        lines.append("")

    if analysis["models"]:
        lines.append("## Data Models\n")
        for model in analysis["models"]:
            lines.append(f"### {model['name']}\n")
            if model["columns"]:
                lines.append("| Column | Type |")
                lines.append("|--------|------|")
                for col in model["columns"]:
                    lines.append(f"| {col['name']} | {col['type']} |")
                lines.append("")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 5. Technical Documentation
# ---------------------------------------------------------------------------

def _generate_technical_doc(
    app_name: str,
    description: str,
    modules: list,
    entities: list,
    pages: list,
    tech_stack: dict,
    analysis: dict,
    product_backlog: dict,
    sprints: list,
) -> str:
    """Generate comprehensive technical documentation."""
    lines: list[str] = []

    lines.append(f"# Technical Documentation — {app_name}\n")
    lines.append(f"## 1. Overview\n")
    lines.append(f"{description}\n")

    # User stories
    if product_backlog.get("user_stories"):
        lines.append("## 2. User Stories\n")
        for i, story in enumerate(product_backlog["user_stories"], 1):
            if isinstance(story, dict):
                story_text = story.get("description", story.get("name", str(story)))
            else:
                story_text = str(story)
            lines.append(f"{i}. {story_text}")
        lines.append("")

    # Tech stack
    lines.append("## 3. Technology Stack\n")
    lines.append("| Component | Technology | Purpose |")
    lines.append("|-----------|-----------|---------|")
    lines.append(f"| Backend Framework | FastAPI | High-performance async REST API |")
    lines.append(f"| ORM | SQLAlchemy | Database abstraction and model management |")
    lines.append(f"| Validation | Pydantic | Request/response data validation |")
    lines.append(f"| Database | {tech_stack.get('database', 'SQLite')} | Data persistence |")
    if analysis["total_frontend_files"] > 0:
        lines.append(f"| Frontend | React + TypeScript | Type-safe UI components |")
        lines.append(f"| Styling | Tailwind CSS | Utility-first CSS framework |")
        lines.append(f"| Build Tool | Vite | Fast development and optimized builds |")
        lines.append(f"| HTTP Client | Axios | API communication |")
        lines.append(f"| Routing | React Router v6 | Client-side navigation |")
    lines.append("")

    # Architecture
    lines.append("## 4. Architecture Design\n")
    enrichments = analysis.get("enrichments", {})
    rationale = enrichments.get("architecture_rationale", "")
    if rationale:
        lines.append(f"{rationale}\n")
    lines.append("### 4.1 Backend Architecture\n")
    lines.append("The backend follows a **layered architecture** pattern:\n")
    lines.append("```")
    lines.append("┌─────────────────────────────────┐")
    lines.append("│          Routes Layer            │  ← HTTP request handling")
    lines.append("│  (FastAPI routers + endpoints)   │")
    lines.append("├─────────────────────────────────┤")
    lines.append("│         Service Layer            │  ← Business logic")
    lines.append("│  (Data processing + validation)  │")
    lines.append("├─────────────────────────────────┤")
    lines.append("│          Model Layer             │  ← Data access")
    lines.append("│   (SQLAlchemy ORM + Pydantic)    │")
    lines.append("├─────────────────────────────────┤")
    lines.append("│          Database                │  ← Persistence")
    lines.append("│        (SQLite file)             │")
    lines.append("└─────────────────────────────────┘")
    lines.append("```\n")

    if analysis["total_frontend_files"] > 0:
        lines.append("### 4.2 Frontend Architecture\n")
        lines.append("The frontend follows a **page-based** architecture:\n")
        lines.append("```")
        lines.append("┌─────────────────────────────────┐")
        lines.append("│          App.tsx                 │  ← Routing + layout")
        lines.append("├─────────────────────────────────┤")
        lines.append("│          Pages                   │  ← Full-page views")
        lines.append("│  (Each page = one route)         │")
        lines.append("├─────────────────────────────────┤")
        lines.append("│        Components                │  ← Reusable UI pieces")
        lines.append("│  (Navbar, forms, cards, etc.)    │")
        lines.append("├─────────────────────────────────┤")
        lines.append("│       Services (api.ts)          │  ← API communication")
        lines.append("│  (Axios client + typed helpers)  │")
        lines.append("└─────────────────────────────────┘")
        lines.append("```\n")

    # Modules detail
    lines.append("## 5. Modules\n")
    for mod in modules:
        mod_name = mod.get("name", "Module")
        lines.append(f"### 5.{modules.index(mod)+1} {mod_name}\n")
        lines.append(f"**Description**: {mod.get('description', 'N/A')}\n")

        endpoints = mod.get("endpoints", [])
        if endpoints:
            lines.append("**Endpoints**:\n")
            lines.append("| Method | Path | Description |")
            lines.append("|--------|------|-------------|")
            for ep in endpoints:
                lines.append(f"| `{ep.get('method', 'GET')}` | `{ep.get('path', '/')}` | {ep.get('description', '')} |")
            lines.append("")

        mod_files = mod.get("files", [])
        if mod_files:
            lines.append("**Files**:\n")
            for f in mod_files:
                lines.append(f"- `{f}`")
            lines.append("")

    # Data Model
    lines.append("## 6. Data Model\n")

    if analysis["models"]:
        # Entity-relationship description
        lines.append("### 6.1 Entities\n")
        for model in analysis["models"]:
            lines.append(f"#### {model['name']}\n")
            lines.append(f"- **File**: `{model['file']}`")
            if model["columns"]:
                lines.append(f"- **Columns**:\n")
                lines.append("| Column | Type |")
                lines.append("|--------|------|")
                for col in model["columns"]:
                    lines.append(f"| `{col['name']}` | `{col['type']}` |")
            lines.append("")

    if entities:
        lines.append("### 6.2 Entity Relationships\n")
        for entity in entities:
            entity_name = entity.get("name", "Entity")
            relations = entity.get("relations", entity.get("relationships", []))
            if relations:
                for rel in relations:
                    if isinstance(rel, str):
                        lines.append(f"- {entity_name} → {rel}")
                    elif isinstance(rel, dict):
                        target = rel.get("target", rel.get("entity", "?"))
                        rel_type = rel.get("type", "relates to")
                        lines.append(f"- {entity_name} **{rel_type}** {target}")
        lines.append("")

    # API Reference — enriched with LLM descriptions
    enrichments = analysis.get("enrichments", {})
    ep_descs = enrichments.get("endpoint_descriptions", {})
    if analysis["api_endpoints"]:
        lines.append("## 7. API Reference\n")
        lines.append("### Base URL: `http://localhost:8000`\n")

        # Group by module
        by_module: dict[str, list] = {}
        for ep in analysis["api_endpoints"]:
            by_module.setdefault(ep["module"], []).append(ep)

        for mod_name, endpoints in by_module.items():
            lines.append(f"### {mod_name.replace('_', ' ').title()}\n")
            lines.append("| Method | Endpoint | Description |")
            lines.append("|--------|----------|-------------|")
            for ep in endpoints:
                ep_key = f"{ep['method']} {ep['path']}"
                ep_desc = ep_descs.get(ep_key, "—")
                lines.append(f"| `{ep['method']}` | `{ep['path']}` | {ep_desc} |")
            lines.append("")

    # Frontend pages
    if analysis["frontend_pages"]:
        lines.append("## 8. Frontend Pages\n")
        lines.append("| Page | File |")
        lines.append("|------|------|")
        for page in analysis["frontend_pages"]:
            lines.append(f"| {page['name']} | `{page['file']}` |")
        lines.append("")

    # Sprint history
    if sprints:
        lines.append("## 9. Development Sprints\n")
        for i, sprint in enumerate(sprints, 1):
            sprint_name = sprint.get("name", f"Sprint {i}")
            sprint_mods = sprint.get("module_names", [])
            sprint_pages = sprint.get("page_names", [])
            lines.append(f"### Sprint {i}: {sprint_name}\n")
            if sprint_mods:
                lines.append(f"- **Modules**: {', '.join(sprint_mods)}")
            if sprint_pages:
                lines.append(f"- **Pages**: {', '.join(sprint_pages)}")
            lines.append("")

    # Deployment
    lines.append("## 10. Deployment\n")
    lines.append("### Local Development\n")
    lines.append("1. Start the backend: `cd backend && uvicorn app.main:application --reload`")
    lines.append("2. Start the frontend: `cd frontend && npm run dev`")
    lines.append("3. Access: `http://localhost:5173`\n")
    lines.append("### Docker\n")
    lines.append("```bash")
    lines.append("docker-compose up --build")
    lines.append("```\n")
    lines.append("### CI/CD\n")
    lines.append("GitHub Actions pipeline runs on push to `main` and `develop`:")
    lines.append("- Backend: Python lint + pytest")
    lines.append("- Frontend: TypeScript check + Vite build")
    lines.append("")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_file(repo_path: str, relative_path: str, content: str) -> None:
    """Write a file to disk."""
    full_path = os.path.join(repo_path, relative_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)
