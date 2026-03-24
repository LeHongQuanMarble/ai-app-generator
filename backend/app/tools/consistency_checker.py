"""Cross-file Consistency Checker — Catches bugs that compilation misses.

This checker does what a senior developer does during code review:
it reads ALL files together and cross-references them to find mismatches.

Checks performed:
1. SQLAlchemy models ↔ routes: columns referenced in queries must exist in models
2. TypeScript types: every type used in a component must be imported
3. Route completeness: every route in App.tsx must have a corresponding page file
4. API completeness: every API function called in pages must exist in api.ts
5. Relationship integrity: SQLAlchemy relationships must reference existing models
"""

from __future__ import annotations

import re

from app.models.state import ProjectState
from app.services.tracing import trace_logger


def run_consistency_checker(state: ProjectState) -> ProjectState:
    """Run all cross-file consistency checks and auto-fix what we can."""
    trace_logger.plan("Consistency Checker", "Cross-referencing all files for inconsistencies")

    generated_code = dict(state.get("generated_code", {}))
    total_fixes = 0

    # ── Check 1: SQLAlchemy column references ──
    n = _fix_sqlalchemy_columns(generated_code)
    total_fixes += n

    # ── Check 2: TypeScript type imports ──
    n = _fix_ts_type_imports(generated_code)
    total_fixes += n

    # ── Check 3: Route → page file existence ──
    n = _fix_missing_routes(generated_code)
    total_fixes += n

    # ── Check 4: API function usage ──
    n = _fix_api_function_imports(generated_code)
    total_fixes += n

    # ── Check 5: SQLAlchemy relationship targets ──
    n = _fix_relationship_imports(generated_code)
    total_fixes += n

    if total_fixes:
        trace_logger.reason("Consistency Checker", f"Applied {total_fixes} cross-file fix(es)")
    else:
        trace_logger.reason("Consistency Checker", "All cross-file checks passed")

    return {**state, "generated_code": generated_code}


# ---------------------------------------------------------------------------
# Check 1: SQLAlchemy columns referenced in routes must exist in models
# ---------------------------------------------------------------------------

def _fix_sqlalchemy_columns(generated_code: dict[str, str]) -> int:
    """Find route code that references Model.column_name where column doesn't exist."""
    fixes = 0

    # Step 1: Parse all SQLAlchemy models to extract their columns
    model_columns: dict[str, set[str]] = {}  # ClassName → {col1, col2, ...}

    for filepath, code in generated_code.items():
        if not filepath.startswith("backend/") or not filepath.endswith(".py"):
            continue
        if "models" not in filepath:
            continue

        # Find ALL top-level class start positions to bound each class body
        all_class_starts = [
            m.start() for m in re.finditer(r'^class\s+\w+', code, re.MULTILINE)
        ]

        # Find class definitions inheriting from Base
        for class_match in re.finditer(r'class\s+(\w+)\s*\([^)]*Base[^)]*\)', code):
            class_name = class_match.group(1)
            columns = set()

            # Determine the boundary: from this class to the next class (or EOF)
            class_body_start = class_match.end()
            next_starts = [p for p in all_class_starts if p > class_match.start() + 1]
            class_body_end = next_starts[0] if next_starts else len(code)
            class_body = code[class_body_start:class_body_end]

            # Find Column(...) definitions within this class only
            for col_match in re.finditer(r'(\w+)\s*=\s*Column\(', class_body):
                columns.add(col_match.group(1))

            # Find relationship(...) definitions within this class only
            for rel_match in re.finditer(r'(\w+)\s*=\s*relationship\(', class_body):
                columns.add(rel_match.group(1))

            model_columns[class_name] = columns

    if not model_columns:
        return 0

    # Step 2: Scan route files for Model.attribute references
    for filepath, code in list(generated_code.items()):
        if not filepath.startswith("backend/") or not filepath.endswith(".py"):
            continue
        if "routes" not in filepath and "services" not in filepath:
            continue

        original = code

        for class_name, columns in model_columns.items():
            # Find ClassName.attribute patterns
            for attr_match in re.finditer(
                rf'{class_name}\.(\w+)',
                code,
            ):
                attr_name = attr_match.group(1)

                # Skip known SQLAlchemy methods/attributes
                if attr_name in {'query', 'metadata', '__tablename__', '__table__',
                                  'id', 'c', 'columns', 'insert', 'update', 'delete',
                                  'select', 'join', 'alias'}:
                    continue

                if attr_name not in columns:
                    # This attribute doesn't exist in the model!
                    trace_logger.act(
                        "Consistency Checker",
                        f"{filepath}: {class_name}.{attr_name} doesn't exist. "
                        f"Available: {sorted(columns)}",
                    )

                    # Auto-fix: replace with .id (safe fallback for order_by)
                    # Check if it's used in order_by context
                    context_start = max(0, attr_match.start() - 50)
                    context = code[context_start:attr_match.end() + 20]

                    if 'order_by' in context.lower():
                        # Replace with .id.desc() or .id
                        old = f"{class_name}.{attr_name}"
                        new = f"{class_name}.id"
                        code = code.replace(old, new)
                        trace_logger.act(
                            "Consistency Checker",
                            f"Replaced {old} → {new} in {filepath}",
                        )
                        fixes += 1

        if code != original:
            generated_code[filepath] = code

    return fixes


# ---------------------------------------------------------------------------
# Check 2: TypeScript types used but not imported
# ---------------------------------------------------------------------------

def _fix_ts_type_imports(generated_code: dict[str, str]) -> int:
    """Ensure every TypeScript type used in useState<Type> or as Type is imported."""
    fixes = 0

    # Step 1: Parse api.ts to find all exported types/interfaces
    api_exports: set[str] = set()
    api_filepath = None

    for filepath, code in generated_code.items():
        if filepath.endswith("api.ts") and "services" in filepath:
            api_filepath = filepath
            # Find all exported interfaces and types
            for match in re.finditer(r'export\s+(?:interface|type)\s+(\w+)', code):
                api_exports.add(match.group(1))
            # Find all exported functions
            for match in re.finditer(r'export\s+const\s+(\w+)', code):
                api_exports.add(match.group(1))
            break

    if not api_exports or not api_filepath:
        return 0

    # Step 2: Check each TSX file for type usage
    for filepath, code in list(generated_code.items()):
        if not filepath.endswith(".tsx"):
            continue

        original = code

        # Find types used in useState<Type>, as Type, : Type
        types_used: set[str] = set()

        # useState<SomeType> or useState<SomeType | null> or useState<SomeType[]>
        for match in re.finditer(r'useState<(\w+)', code):
            types_used.add(match.group(1))

        # Variables typed as : SomeType
        for match in re.finditer(r':\s*(\w+)\s*[;,\)\]\|&]', code):
            types_used.add(match.group(1))

        # Filter to only types that exist in api.ts exports
        api_types_used = types_used & api_exports

        if not api_types_used:
            continue

        # Find what's already imported from api.ts
        import_match = re.search(
            r"import\s*\{([^}]+)\}\s*from\s*['\"]\.\.?/services/api['\"]",
            code,
        )

        if import_match:
            current_imports = {name.strip() for name in import_match.group(1).split(",")}
        else:
            current_imports = set()

        # Find missing types
        missing = api_types_used - current_imports

        if not missing:
            continue

        if import_match:
            # Extend existing import line
            new_imports = sorted(current_imports | missing)
            new_import_str = ", ".join(new_imports)
            old_import_line = import_match.group(0)
            path_match = re.search(r"from\s*(['\"]\.\.?/services/api['\"])", old_import_line)
            if path_match:
                new_import_line = f"import {{ {new_import_str} }} from {path_match.group(1)}"
                code = code.replace(old_import_line, new_import_line)
        else:
            # No import from api.ts yet — create one at the top of the file
            # Determine relative path: pages/ → ../services/api, components/ → ../services/api
            import_names = ", ".join(sorted(missing))
            new_import_line = f"import {{ {import_names} }} from '../services/api';\n"
            # Insert after last import statement, or at top of file
            last_import_end = 0
            for m in re.finditer(r'^import\s+.+$', code, re.MULTILINE):
                last_import_end = m.end()
            if last_import_end:
                code = code[:last_import_end] + "\n" + new_import_line + code[last_import_end:]
            else:
                code = new_import_line + code

        trace_logger.act(
            "Consistency Checker",
            f"Added missing type import(s) in {filepath}: {missing}",
        )
        fixes += len(missing)

        if code != original:
            generated_code[filepath] = code

    return fixes


# ---------------------------------------------------------------------------
# Check 3: Routes in App.tsx must have corresponding page files
# ---------------------------------------------------------------------------

def _fix_missing_routes(generated_code: dict[str, str]) -> int:
    """Check that every <Route element={<PageComponent />} /> has a matching page file.

    If a page file is missing, generate a functional placeholder component so the
    app at least compiles and renders something instead of crashing.
    """
    fixes = 0

    app_tsx = None
    for filepath in generated_code:
        if filepath.endswith("App.tsx"):
            app_tsx = filepath
            break

    if not app_tsx:
        return 0

    code = generated_code[app_tsx]

    # Find all imported page components and their expected file paths
    imported_pages: dict[str, str] = {}  # ComponentName → file path
    for match in re.finditer(
        r"import\s+(\w+)\s+from\s+['\"]\./(pages/\w+)['\"]",
        code,
    ):
        imported_pages[match.group(1)] = f"frontend/src/{match.group(2)}.tsx"

    # Find route paths for each component so we can generate useful placeholders
    component_routes: dict[str, str] = {}  # ComponentName → route path
    for match in re.finditer(r'path="([^"]*)"[^>]*element=\{\s*<(\w+)', code):
        component_routes[match.group(2)] = match.group(1)
    # Also match element before path
    for match in re.finditer(r'element=\{\s*<(\w+)[^}]*\}[^>]*path="([^"]*)"', code):
        component_routes[match.group(1)] = match.group(2)

    # Check and fix each route
    for component_name, expected_file in imported_pages.items():
        if expected_file in generated_code:
            continue

        route_path = component_routes.get(component_name, "/")

        # Determine what kind of page this is from the name and route
        has_param = ":id" in route_path or ":task_id" in route_path or ":project_id" in route_path
        is_form = "new" in route_path.lower() or "create" in route_path.lower() or "edit" in route_path.lower()
        is_list = "list" in component_name.lower() or component_name.lower().endswith("page") and not has_param and not is_form

        # Generate a functional placeholder
        imports = ["import { useState, useEffect } from 'react'"]
        if has_param:
            imports.append("import { useParams, Link } from 'react-router-dom'")
        elif is_form:
            imports.append("import { useNavigate } from 'react-router-dom'")
        else:
            imports.append("import { Link } from 'react-router-dom'")

        # Build component body
        if has_param:
            body = (
                "  const { id } = useParams<{ id: string }>();\n"
                "  if (!id) return <div className=\"p-8\">Not found</div>;\n"
                "\n"
                "  return (\n"
                "    <div className=\"min-h-screen bg-gray-50 p-8\">\n"
                "      <div className=\"max-w-4xl mx-auto\">\n"
                f"        <h1 className=\"text-2xl font-bold mb-4\">{component_name.replace('Page', '')} Detail</h1>\n"
                "        <p className=\"text-gray-600\">Viewing item #{id}</p>\n"
                "        <Link to=\"/\" className=\"mt-4 inline-block text-indigo-600 hover:text-indigo-500\">Back</Link>\n"
                "      </div>\n"
                "    </div>\n"
                "  );\n"
            )
        elif is_form:
            body = (
                "  const navigate = useNavigate();\n"
                "\n"
                "  return (\n"
                "    <div className=\"min-h-screen bg-gray-50 p-8\">\n"
                "      <div className=\"max-w-2xl mx-auto\">\n"
                f"        <h1 className=\"text-2xl font-bold mb-4\">New {component_name.replace('Page', '').replace('New', '').replace('Create', '')}</h1>\n"
                "        <p className=\"text-gray-600\">Form placeholder — connect to API</p>\n"
                "        <button onClick={() => navigate(-1)} className=\"mt-4 px-4 py-2 bg-indigo-600 text-white rounded-md\">Go Back</button>\n"
                "      </div>\n"
                "    </div>\n"
                "  );\n"
            )
        else:
            body = (
                "  return (\n"
                "    <div className=\"min-h-screen bg-gray-50 p-8\">\n"
                "      <div className=\"max-w-7xl mx-auto\">\n"
                f"        <h1 className=\"text-2xl font-bold mb-4\">{component_name.replace('Page', '')}</h1>\n"
                "        <p className=\"text-gray-600\">This page is under construction.</p>\n"
                "      </div>\n"
                "    </div>\n"
                "  );\n"
            )

        page_code = (
            f"{chr(10).join(imports)};\n"
            f"\n"
            f"const {component_name} = () => {{\n"
            f"{body}"
            f"}};\n"
            f"\n"
            f"export default {component_name};\n"
        )

        generated_code[expected_file] = page_code
        fixes += 1
        trace_logger.act(
            "Consistency Checker",
            f"Generated placeholder page: {expected_file} for route '{route_path}'",
        )

    return fixes


# ---------------------------------------------------------------------------
# Check 4: API functions called in pages must exist in api.ts
# ---------------------------------------------------------------------------

def _fix_api_function_imports(generated_code: dict[str, str]) -> int:
    """Check that every function imported from api.ts actually exists there.

    Instead of removing missing imports (which breaks runtime), generate stub
    functions in api.ts so the page code works end-to-end.
    """
    fixes = 0

    # Find api.ts filepath and its current exports
    api_filepath: str | None = None
    api_exports: set[str] = set()
    for filepath, code in generated_code.items():
        if filepath.endswith("api.ts") and "services" in filepath:
            api_filepath = filepath
            for match in re.finditer(r'export\s+(?:const|interface|type|function)\s+(\w+)', code):
                api_exports.add(match.group(1))
            break

    if not api_filepath:
        return 0

    # Collect ALL missing names across all frontend files
    all_missing: set[str] = set()
    for filepath, code in generated_code.items():
        if not filepath.endswith((".ts", ".tsx")):
            continue

        import_match = re.search(
            r"import\s*\{([^}]+)\}\s*from\s*['\"]\.\.?/services/api['\"]",
            code,
        )
        if not import_match:
            continue

        imported_names = {name.strip() for name in import_match.group(1).split(",") if name.strip()}
        missing = imported_names - api_exports
        all_missing.update(missing)

    if not all_missing:
        return 0

    # Generate stubs for missing functions/types in api.ts
    api_code = generated_code[api_filepath]
    stubs: list[str] = []

    for name in sorted(all_missing):
        # Determine if it's a type (PascalCase without verb prefix) or a function
        is_type = (
            name[0].isupper()
            and not name.startswith(("get", "set", "create", "update", "delete", "fetch", "post"))
        )

        if is_type:
            # Generate an interface stub: e.g. "Task" → export interface Task { id: number; }
            stubs.append(
                f"\n// Auto-generated stub — update fields to match your backend\n"
                f"export interface {name} {{\n"
                f"  id: number;\n"
                f"  [key: string]: unknown;\n"
                f"}}\n"
            )
            trace_logger.act(
                "Consistency Checker",
                f"Generated interface stub for '{name}' in api.ts",
            )
        else:
            # Generate a function stub by inferring the endpoint from the name
            # e.g. getProjects → GET /projects, createTask → POST /tasks
            endpoint, method = _infer_endpoint(name)
            if method == "GET":
                stubs.append(
                    f"\n// Auto-generated stub — verify endpoint path matches backend\n"
                    f"export const {name} = async (): Promise<any> => {{\n"
                    f"  const response = await api.get('{endpoint}');\n"
                    f"  return response.data;\n"
                    f"}};\n"
                )
            elif method == "DELETE":
                stubs.append(
                    f"\n// Auto-generated stub — verify endpoint path matches backend\n"
                    f"export const {name} = async (id: number): Promise<void> => {{\n"
                    f"  await api.delete(`{endpoint}/${{id}}`);\n"
                    f"}};\n"
                )
            else:
                stubs.append(
                    f"\n// Auto-generated stub — verify endpoint path matches backend\n"
                    f"export const {name} = async (data: any): Promise<any> => {{\n"
                    f"  const response = await api.{method.lower()}('{endpoint}', data);\n"
                    f"  return response.data;\n"
                    f"}};\n"
                )
            trace_logger.act(
                "Consistency Checker",
                f"Generated function stub for '{name}' → {method} {endpoint} in api.ts",
            )

        fixes += 1

    if stubs:
        generated_code[api_filepath] = api_code + "\n" + "\n".join(stubs)

    return fixes


def _infer_endpoint(func_name: str) -> tuple[str, str]:
    """Infer REST endpoint path and HTTP method from a function name.

    Examples:
        getProjects   → ('/projects', 'GET')
        createTask    → ('/tasks', 'POST')
        updateProject → ('/projects', 'PUT')
        deleteTask    → ('/tasks', 'DELETE')
        loginUser     → ('/auth/login', 'POST')
        registerUser  → ('/auth/register', 'POST')
        fetchTasks    → ('/tasks', 'GET')
    """
    name = func_name

    # Auth-related functions
    if "login" in name.lower():
        return "/auth/login", "POST"
    if "register" in name.lower():
        return "/auth/register", "POST"
    if "logout" in name.lower():
        return "/auth/logout", "POST"

    # Strip common verb prefixes to get the resource name
    method = "GET"
    resource = name

    prefixes = [
        ("get", "GET"), ("fetch", "GET"), ("list", "GET"),
        ("create", "POST"), ("add", "POST"), ("post", "POST"),
        ("update", "PUT"), ("edit", "PUT"), ("patch", "PUT"),
        ("delete", "DELETE"), ("remove", "DELETE"),
    ]

    for prefix, http_method in prefixes:
        if name.lower().startswith(prefix):
            method = http_method
            resource = name[len(prefix):]
            break

    # Convert PascalCase/camelCase resource to kebab path
    # e.g. "Projects" → "projects", "TaskItems" → "task-items"
    if resource:
        # Insert hyphen before uppercase letters and lowercase everything
        path_parts = re.sub(r'([A-Z])', r' \1', resource).strip().lower().split()
        endpoint = "/" + "-".join(path_parts)
        # Handle pluralization: /project → /projects
        if not endpoint.endswith("s"):
            endpoint += "s"
    else:
        endpoint = "/"

    return endpoint, method


# ---------------------------------------------------------------------------
# Check 5: SQLAlchemy relationship targets must all be imported
# ---------------------------------------------------------------------------

def _fix_relationship_imports(generated_code: dict[str, str]) -> int:
    """Ensure all models are imported in main.py so SQLAlchemy can resolve relationships."""
    fixes = 0

    # Find all model class names
    model_classes: dict[str, str] = {}  # ClassName → module path
    for filepath, code in generated_code.items():
        if not filepath.startswith("backend/") or "models" not in filepath:
            continue
        if not filepath.endswith(".py") or "__init__" in filepath:
            continue

        for match in re.finditer(r'class\s+(\w+)\s*\([^)]*Base[^)]*\)', code):
            module = filepath.replace("backend/", "").replace("/", ".").replace(".py", "")
            model_classes[match.group(1)] = module

    if not model_classes:
        return 0

    # Check main.py imports all model modules
    main_key = "backend/app/main.py"
    if main_key not in generated_code:
        return 0

    main_code = generated_code[main_key]

    missing_imports = []
    for class_name, module_path in model_classes.items():
        # Check if the module is imported in any form
        module_escaped = re.escape(module_path)
        if not re.search(rf'(?:from\s+{module_escaped}|import\s+{module_escaped})', main_code):
            missing_imports.append(module_path)

    if not missing_imports:
        return 0

    # Add missing imports before create_all or after last import
    import_lines = "\n".join(f"import {mod}" for mod in sorted(set(missing_imports)))

    create_all_match = re.search(r'^.*(?:create_all|metadata).*$', main_code, re.MULTILINE)
    if create_all_match:
        insert_pos = create_all_match.start()
        main_code = (
            main_code[:insert_pos]
            + f"# Auto-imported: ensure all models registered for relationships\n"
            + import_lines + "\n\n"
            + main_code[insert_pos:]
        )
    else:
        # Add after last import
        last_import = 0
        for m in re.finditer(r'^(?:from|import)\s+.+$', main_code, re.MULTILINE):
            last_import = m.end()
        if last_import:
            main_code = (
                main_code[:last_import]
                + "\n" + import_lines + "\n"
                + main_code[last_import:]
            )

    generated_code[main_key] = main_code
    fixes += len(missing_imports)
    trace_logger.act(
        "Consistency Checker",
        f"Added {len(missing_imports)} missing model import(s) in main.py: {missing_imports}",
    )

    return fixes
