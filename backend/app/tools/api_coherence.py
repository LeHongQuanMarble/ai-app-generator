"""API Coherence Checker — Deterministic validation that frontend API calls
match actual backend endpoints. No LLM needed, purely static analysis."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models.state import ProjectState
from app.services.tracing import trace_logger


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class BackendEndpoint:
    method: str          # GET, POST, PUT, PATCH, DELETE
    full_path: str       # /api/auth/register
    relative_path: str   # /auth/register  (after /api)
    file: str            # backend/app/routes/auth.py
    params: list[str] = field(default_factory=list)  # path params like {id}


@dataclass
class FrontendCall:
    method: str          # get, post, put, patch, delete
    path: str            # /auth/register  (relative to baseURL)
    file: str            # frontend/src/services/api.ts
    line_hint: str       # the matching line for context
    params: list[str] = field(default_factory=list)


@dataclass
class Mismatch:
    frontend_file: str
    frontend_call: str     # e.g. "POST /auth/registre"
    issue: str             # what's wrong
    suggestion: str        # how to fix


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def check_api_coherence(state: ProjectState) -> ProjectState:
    """Compare frontend API calls against backend endpoints and report mismatches."""
    trace_logger.plan("API Checker", "Verifying frontend↔backend API coherence")

    generated_code = dict(state.get("generated_code", {}))

    # Step 1: Extract all backend endpoints
    backend_endpoints = _extract_backend_endpoints(generated_code)
    if not backend_endpoints:
        trace_logger.reason("API Checker", "No backend endpoints found — skipping")
        return {**state, "generated_code": generated_code}

    trace_logger.act(
        "API Checker",
        f"Found {len(backend_endpoints)} backend endpoint(s)",
    )

    # Step 2: Extract all frontend API calls
    frontend_calls = _extract_frontend_calls(generated_code)
    if not frontend_calls:
        trace_logger.reason("API Checker", "No frontend API calls found — skipping")
        return {**state, "generated_code": generated_code}

    trace_logger.act(
        "API Checker",
        f"Found {len(frontend_calls)} frontend API call(s)",
    )

    # Step 3: Compare and find mismatches
    mismatches = _find_mismatches(backend_endpoints, frontend_calls)

    if not mismatches:
        trace_logger.reason("API Checker", "All frontend calls match backend endpoints!")
        return {**state, "generated_code": generated_code}

    trace_logger.reason(
        "API Checker",
        f"Found {len(mismatches)} mismatch(es) — auto-fixing",
    )

    # Step 4: Auto-fix mismatches in frontend code
    fixes_applied = _auto_fix_mismatches(mismatches, backend_endpoints, generated_code)

    trace_logger.reason("API Checker", f"Applied {fixes_applied} path fix(es)")

    # Step 5: Check for format mismatches (JSON vs form-data)
    format_fixes = _fix_form_data_endpoints(generated_code)
    if format_fixes:
        trace_logger.reason("API Checker", f"Fixed {format_fixes} OAuth2/form-data endpoint(s) → JSON body")

    return {**state, "generated_code": generated_code}


# ---------------------------------------------------------------------------
# Backend endpoint extraction
# ---------------------------------------------------------------------------

def _extract_backend_endpoints(generated_code: dict[str, str]) -> list[BackendEndpoint]:
    """Parse main.py + route files to get all registered endpoints.

    Supports multiple import styles:
    - from app.routes.auth import router as auth_router
    - from app.routes import auth, tasks
    - import app.routes.auth
    And include_router patterns:
    - app.include_router(auth_router, prefix="/api/auth")
    - app.include_router(auth.router, prefix="/api/auth")
    """
    main_code = generated_code.get("backend/app/main.py", "")
    if not main_code:
        return []

    # Build a mapping: module_name → prefix
    # We parse include_router calls to get (variable_expression, prefix)
    module_to_prefix: dict[str, str] = {}

    # Pattern A: include_router(auth_router, prefix="/api/auth")
    # Pattern B: include_router(auth.router, prefix="/api/auth")
    for match in re.finditer(
        r'include_router\(\s*([\w.]+).*?prefix\s*=\s*["\']([^"\']+)["\']',
        main_code, re.DOTALL
    ):
        var_expr = match.group(1)  # "auth_router" or "auth.router"
        prefix = match.group(2)    # "/api/auth"

        # Resolve to module name
        if "." in var_expr:
            # auth.router → module is "auth"
            module_name = var_expr.split(".")[0]
        else:
            # auth_router → try to find which module it was imported from
            module_name = _resolve_router_var(var_expr, main_code)

        if module_name:
            module_to_prefix[module_name] = prefix

    endpoints: list[BackendEndpoint] = []

    for module_name, prefix in module_to_prefix.items():
        route_file = f"backend/app/routes/{module_name}.py"
        code = generated_code.get(route_file, "")
        if not code:
            continue

        for match in re.finditer(
            r'@router\.(get|post|put|patch|delete)\(\s*["\'](/[^"\']*)["\']', code
        ):
            method = match.group(1).upper()
            path = match.group(2)
            full_path = prefix + path
            params = re.findall(r'\{(\w+)\}', path)

            # Relative path (strip /api prefix if present)
            relative = full_path
            if relative.startswith("/api"):
                relative = relative[4:]

            endpoints.append(BackendEndpoint(
                method=method,
                full_path=full_path,
                relative_path=relative,
                file=route_file,
                params=params,
            ))

    return endpoints


def _resolve_router_var(var_name: str, main_code: str) -> str | None:
    """Resolve a router variable name to its module name.

    E.g., auth_router → 'auth' by finding 'from app.routes.auth import router as auth_router'
    """
    # Pattern: from app.routes.X import router as VAR
    match = re.search(
        rf'from\s+app\.routes\.(\w+)\s+import\s+router\s+as\s+{re.escape(var_name)}',
        main_code
    )
    if match:
        return match.group(1)

    # Pattern: from app.routes.X import VAR (where VAR is 'router' renamed)
    # This handles the case where the variable name IS the module name + _router
    # e.g., auth_router → auth
    if var_name.endswith("_router"):
        return var_name[:-7]  # strip _router

    return None


# ---------------------------------------------------------------------------
# Frontend API call extraction
# ---------------------------------------------------------------------------

def _extract_frontend_calls(generated_code: dict[str, str]) -> list[FrontendCall]:
    """Extract all API calls from frontend code (api.ts + direct axios/fetch calls)."""
    calls: list[FrontendCall] = []

    for filepath, code in generated_code.items():
        if not filepath.startswith("frontend/"):
            continue
        if not filepath.endswith((".ts", ".tsx")):
            continue

        # Pattern 1: api.get("/path"), api.post<Type>("/path", ...), etc.
        # Handles TypeScript generics like api.post<User>('/register', payload)
        for match in re.finditer(
            r'api\.(get|post|put|patch|delete)(?:<[^>]*>)?\s*\(\s*["\'](/[^"\']*)["\']',
            code
        ):
            method = match.group(1).upper()
            path = match.group(2)
            calls.append(FrontendCall(
                method=method,
                path=path,
                file=filepath,
                line_hint=match.group(0),
                params=re.findall(r'\$\{(\w+)\}', path),
            ))

        # Pattern 2: api.get<Type>(`/path/${id}`), template literals with generics
        for match in re.finditer(
            r'api\.(get|post|put|patch|delete)(?:<[^>]*>)?\s*\(\s*`(/[^`]*)`',
            code
        ):
            method = match.group(1).upper()
            raw_path = match.group(2)
            # Normalize template literals: ${id} → {id}
            normalized = re.sub(r'\$\{(\w+)\}', r'{\1}', raw_path)
            calls.append(FrontendCall(
                method=method,
                path=normalized,
                file=filepath,
                line_hint=match.group(0),
                params=re.findall(r'\$\{(\w+)\}', raw_path),
            ))

        # Pattern 3: axios.get("http://localhost:8000/api/...") direct calls
        for match in re.finditer(
            r'axios\.(get|post|put|patch|delete)\s*\(\s*[`"\'](https?://[^`"\']*)[`"\']',
            code
        ):
            method = match.group(1).upper()
            url = match.group(2)
            # Extract path after /api
            api_match = re.search(r'/api(/[^`"\']*)', url)
            if api_match:
                path = re.sub(r'\$\{(\w+)\}', r'{\1}', api_match.group(1))
                calls.append(FrontendCall(
                    method=method,
                    path=path,
                    file=filepath,
                    line_hint=match.group(0),
                    params=re.findall(r'\{(\w+)\}', path),
                ))

        # Pattern 4: fetch("/api/...") calls
        for match in re.finditer(
            r'fetch\s*\(\s*[`"\'](?:https?://[^/]*)?(\/api\/[^`"\']*)[`"\']',
            code
        ):
            path = match.group(1)
            # Strip /api prefix
            if path.startswith("/api"):
                path = path[4:]
            path = re.sub(r'\$\{(\w+)\}', r'{\1}', path)
            calls.append(FrontendCall(
                method="GET",  # fetch default
                path=path,
                file=filepath,
                line_hint=match.group(0),
            ))

    # Deduplicate
    seen = set()
    unique: list[FrontendCall] = []
    for call in calls:
        key = (call.method, call.path, call.file)
        if key not in seen:
            seen.add(key)
            unique.append(call)

    return unique


# ---------------------------------------------------------------------------
# Mismatch detection
# ---------------------------------------------------------------------------

def _normalize_path(path: str) -> str:
    """Normalize a path for comparison: strip trailing /, query strings, lowercase, normalize params."""
    p = path.split("?")[0]  # strip query string
    p = p.rstrip("/")
    if not p:
        p = "/"
    # Normalize all path params to {param}
    p = re.sub(r'\{[^}]+\}', '{param}', p)
    return p.lower()


def _find_mismatches(
    backend: list[BackendEndpoint],
    frontend: list[FrontendCall],
) -> list[Mismatch]:
    """Find frontend calls that don't match any backend endpoint."""
    mismatches: list[Mismatch] = []

    # Build lookup from normalized backend paths
    backend_lookup: dict[str, list[BackendEndpoint]] = {}
    for ep in backend:
        norm = _normalize_path(ep.relative_path)
        backend_lookup.setdefault(norm, []).append(ep)

    # Also build method+path lookup
    backend_exact: set[tuple[str, str]] = set()
    for ep in backend:
        norm = _normalize_path(ep.relative_path)
        backend_exact.add((ep.method, norm))

    for call in frontend:
        norm_path = _normalize_path(call.path)

        # Check 1: Does the path exist at all?
        if norm_path not in backend_lookup:
            # Try to find a close match
            best_ep = _find_closest_endpoint(norm_path, call.method, backend)
            if best_ep:
                mismatches.append(Mismatch(
                    frontend_file=call.file,
                    frontend_call=f"{call.method} {call.path}",
                    issue=f"Path '{call.path}' does not match any backend endpoint",
                    suggestion=f"Did you mean '{best_ep.relative_path}'? (endpoint: {best_ep.method} {best_ep.full_path} in {best_ep.file})",
                ))
            else:
                mismatches.append(Mismatch(
                    frontend_file=call.file,
                    frontend_call=f"{call.method} {call.path}",
                    issue=f"Path '{call.path}' does not match any backend endpoint",
                    suggestion=f"Available paths: {', '.join(ep.relative_path for ep in backend[:10])}",
                ))
            continue

        # Check 2: Does the method match?
        if (call.method, norm_path) not in backend_exact:
            available_methods = [
                ep.method for ep in backend_lookup[norm_path]
            ]
            mismatches.append(Mismatch(
                frontend_file=call.file,
                frontend_call=f"{call.method} {call.path}",
                issue=f"Method {call.method} not available for '{call.path}'. Available: {available_methods}",
                suggestion=f"Change method to {available_methods[0]}",
            ))

    return mismatches


def _find_closest_endpoint(
    target_norm: str,
    method: str,
    endpoints: list[BackendEndpoint],
) -> BackendEndpoint | None:
    """Find the closest matching backend endpoint for a wrong frontend path.

    Matching strategies (in priority order):
    1. Exact suffix match: /register → /auth/register (frontend missing the module prefix)
    2. Same last segment + same method: /register → /auth/register
    3. Fuzzy segment matching
    """
    target_parts = [p for p in target_norm.strip("/").split("/") if p]
    if not target_parts:
        return None

    last_segment = target_parts[-1]
    best_ep: BackendEndpoint | None = None
    best_score = 0.0

    for ep in endpoints:
        ep_norm = _normalize_path(ep.relative_path)
        ep_parts = [p for p in ep_norm.strip("/").split("/") if p]
        if not ep_parts:
            continue

        score = 0.0

        # Strategy 1: target is a suffix of the endpoint path
        # /register matches /auth/register, /login matches /auth/login
        if ep_norm.endswith("/" + target_norm.lstrip("/")) or ep_norm == target_norm:
            score += 10.0

        # Strategy 2: last segment matches (most important)
        if ep_parts[-1] == last_segment:
            score += 5.0
        elif last_segment in ep_parts[-1] or ep_parts[-1] in last_segment:
            score += 2.0

        # Strategy 3: matching segments
        for t in target_parts:
            for e in ep_parts:
                if t == e or t == "{param}" or e == "{param}":
                    score += 1.0
                elif t in e or e in t:
                    score += 0.3

        # Bonus: same HTTP method
        if ep.method == method:
            score += 2.0

        # Bonus: similar number of segments
        if len(target_parts) == len(ep_parts):
            score += 0.5
        elif abs(len(target_parts) - len(ep_parts)) == 1:
            score += 0.25  # off by one (likely missing prefix)

        if score > best_score:
            best_score = score
            best_ep = ep

    # Only return if we have a reasonable match
    if best_score >= 3.0:
        return best_ep
    return None


# ---------------------------------------------------------------------------
# Auto-fix
# ---------------------------------------------------------------------------

def _auto_fix_mismatches(
    mismatches: list[Mismatch],
    backend_endpoints: list[BackendEndpoint],
    generated_code: dict[str, str],
) -> int:
    """Auto-fix frontend code where possible (wrong paths → correct paths)."""
    fixes = 0

    for mm in mismatches:
        if "Did you mean" not in mm.suggestion:
            continue

        # Extract the suggested correct path
        match = re.search(r"Did you mean '([^']+)'", mm.suggestion)
        if not match:
            continue

        correct_path = match.group(1)

        # Extract the wrong path from the frontend call
        parts = mm.frontend_call.split(" ", 1)
        if len(parts) != 2:
            continue
        wrong_path = parts[1]

        # Fix in the frontend file
        file_code = generated_code.get(mm.frontend_file, "")
        if not file_code:
            continue

        # Replace the wrong path with the correct one
        # Handle both quoted strings and template literals
        updated = file_code

        # Try exact replacement with quotes
        for quote in ['"', "'", '`']:
            old = f"{quote}{wrong_path}{quote}"
            new = f"{quote}{correct_path}{quote}"
            if old in updated:
                updated = updated.replace(old, new)
                break

            # Also try with /api prefix (in case frontend uses full path)
            old_full = f"{quote}/api{wrong_path}{quote}"
            new_full = f"{quote}/api{correct_path}{quote}"
            if old_full in updated:
                updated = updated.replace(old_full, new_full)
                break

        if updated != file_code:
            generated_code[mm.frontend_file] = updated
            fixes += 1
            trace_logger.act(
                "API Checker",
                f"Fixed {mm.frontend_file}: '{wrong_path}' → '{correct_path}'",
            )
        else:
            trace_logger.reason(
                "API Checker",
                f"Could not auto-fix in {mm.frontend_file}: {mm.issue} — {mm.suggestion}",
            )

    return fixes


# ---------------------------------------------------------------------------
# Fix OAuth2PasswordRequestForm → JSON body
# ---------------------------------------------------------------------------

def _fix_form_data_endpoints(generated_code: dict[str, str]) -> int:
    """Detect backend endpoints using OAuth2PasswordRequestForm and replace
    with a JSON-body Pydantic model. The frontend sends JSON, not form-data.

    Dynamically derives the schema name from the function name:
        def login(...)   → class LoginRequest(BaseModel)
        def sign_in(...) → class SignInRequest(BaseModel)
    """
    fixes = 0

    for filepath, code in list(generated_code.items()):
        if not filepath.startswith("backend/") or not filepath.endswith(".py"):
            continue

        if "OAuth2PasswordRequestForm" not in code:
            continue

        original = code

        # Find all functions using OAuth2PasswordRequestForm
        form_usages = list(re.finditer(
            r'def\s+(\w+)\s*\([^)]*?(\w+)\s*:\s*OAuth2PasswordRequestForm\s*=\s*Depends\(\)',
            code,
        ))

        if not form_usages:
            continue

        for match in form_usages:
            func_name = match.group(1)    # e.g., "login", "authenticate"
            old_var = match.group(2)      # e.g., "form_data"

            # Derive schema name from function name: login → LoginRequest
            schema_name = func_name.replace("_", " ").title().replace(" ", "") + "Request"
            new_var = "credentials"

            # Step 1: Add schema if it doesn't exist
            if f"class {schema_name}" not in code:
                # Detect fields from usage: old_var.username, old_var.password, etc.
                field_names = set(re.findall(rf'{re.escape(old_var)}\.(\w+)', code))
                if not field_names:
                    field_names = {"username", "password"}  # sensible default

                fields = "\n".join(f"    {f}: str" for f in sorted(field_names))
                schema = f"\n\nclass {schema_name}(BaseModel):\n{fields}\n"

                # Insert after last import
                last_import = 0
                for m in re.finditer(r'^(?:from|import)\s+.+$', code, re.MULTILINE):
                    last_import = m.end()
                if last_import:
                    code = code[:last_import] + schema + code[last_import:]

            # Step 2: Replace function signature
            code = re.sub(
                rf'({re.escape(old_var)})\s*:\s*OAuth2PasswordRequestForm\s*=\s*Depends\(\)',
                f'{new_var}: {schema_name}',
                code,
            )

            # Step 3: Replace variable usages
            if old_var != new_var:
                code = re.sub(rf'\b{re.escape(old_var)}\.', f'{new_var}.', code)

        # Step 4: Remove OAuth2PasswordRequestForm import
        code = re.sub(r',\s*OAuth2PasswordRequestForm', '', code)
        code = re.sub(r'OAuth2PasswordRequestForm\s*,\s*', '', code)
        code = re.sub(
            r'from\s+fastapi\.security\s+import\s+OAuth2PasswordRequestForm\s*\n',
            '', code,
        )
        code = re.sub(r'from\s+fastapi\.security\s+import\s*\n', '', code)

        # Step 5: Ensure BaseModel is imported
        if "BaseModel)" in code and "BaseModel" not in code.split("class")[0]:
            if "from pydantic import" in code:
                pydantic_match = re.search(r'from pydantic import ([^\n]+)', code)
                if pydantic_match and "BaseModel" not in pydantic_match.group(1):
                    code = code.replace(
                        pydantic_match.group(0),
                        pydantic_match.group(0).rstrip() + ", BaseModel",
                    )
            else:
                code = "from pydantic import BaseModel\n" + code

        if code != original:
            generated_code[filepath] = code
            fixes += 1
            trace_logger.act(
                "API Checker",
                f"Fixed {filepath}: replaced OAuth2PasswordRequestForm → JSON body",
            )

    return fixes
