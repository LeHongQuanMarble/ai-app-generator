"""Frontend Safeguard — Static auto-fixer for common React/TypeScript bugs.

Scans generated frontend code for known dangerous patterns and fixes them
automatically, without calling any LLM. Runs after frontend_dev in the pipeline.
"""

from __future__ import annotations

import re

from app.models.state import ProjectState
from app.services.tracing import trace_logger


def run_frontend_safeguard(state: ProjectState) -> ProjectState:
    """Scan and fix common frontend bugs in generated code."""
    trace_logger.plan("Frontend Safeguard", "Scanning frontend code for common bugs")

    generated_code = dict(state.get("generated_code", {}))
    total_fixes = 0

    for filepath, code in list(generated_code.items()):
        if not filepath.startswith("frontend/"):
            continue
        if not filepath.endswith((".ts", ".tsx")):
            continue

        original = code
        fixes = []

        # --- Fix 1: useParams without guard ---
        code, n = _fix_unguarded_use_params(code, filepath)
        if n:
            fixes.append(f"useParams guard ({n})")

        # --- Fix 2: Array state initialized as undefined ---
        code, n = _fix_array_state_init(code)
        if n:
            fixes.append(f"array init ({n})")

        # --- Fix 3: .map/.filter/.find on potentially undefined ---
        code, n = _fix_unsafe_array_methods(code)
        if n:
            fixes.append(f"safe array access ({n})")

        # --- Fix 4: localStorage without null check ---
        code, n = _fix_localstorage_null(code)
        if n:
            fixes.append(f"localStorage null check ({n})")

        # --- Fix 5: Missing async error handling in useEffect ---
        code, n = _fix_useeffect_error_handling(code)
        if n:
            fixes.append(f"useEffect try/catch ({n})")

        if code != original:
            generated_code[filepath] = code
            total_fixes += len(fixes)
            trace_logger.act(
                "Frontend Safeguard",
                f"Fixed {filepath}: {', '.join(fixes)}",
            )

    if total_fixes:
        trace_logger.reason("Frontend Safeguard", f"Applied {total_fixes} automatic fix(es)")
    else:
        trace_logger.reason("Frontend Safeguard", "No common bugs found")

    return {**state, "generated_code": generated_code}


# ---------------------------------------------------------------------------
# Fix 1: useParams without guard
# ---------------------------------------------------------------------------

def _fix_unguarded_use_params(code: str, filepath: str) -> tuple[str, int]:
    """Detect Number(paramId) or parseInt(paramId) from useParams without a guard.

    Transforms:
        const { taskId } = useParams();
        ...
        getTask(Number(taskId))

    Into:
        const { taskId } = useParams();
        const _taskIdNum = taskId ? parseInt(taskId, 10) : NaN;
        ...  (with guard at top of component)
    """
    if "useParams" not in code:
        return code, 0

    fixes = 0

    # Find all destructured params from useParams
    # e.g., const { id } = useParams()  or  const { taskId } = useParams<...>()
    params_match = re.search(
        r'const\s*\{\s*([^}]+)\}\s*=\s*useParams(?:<[^>]*>)?\s*\(\s*\)',
        code,
    )
    if not params_match:
        return code, 0

    param_names = [p.strip() for p in params_match.group(1).split(",")]

    for param in param_names:
        if not param:
            continue

        # Check if there's a Number(param) or parseInt(param) usage without a prior guard
        has_number_call = re.search(
            rf'(?:Number|parseInt)\s*\(\s*{re.escape(param)}\s*(?:,\s*10\s*)?\)',
            code,
        )
        if not has_number_call:
            continue

        # Check if there's already a guard: if (!param) or if (param === undefined)
        has_guard = re.search(
            rf'if\s*\(\s*!{re.escape(param)}\s*\)|'
            rf'if\s*\(\s*{re.escape(param)}\s*===?\s*undefined\s*\)|'
            rf'{re.escape(param)}\s*\?\s*parseInt',
            code,
        )
        if has_guard:
            continue

        # Step 1: Replace all Number(param) / parseInt(param) with safe var FIRST
        safe_var = f"_{param}Num"

        code = re.sub(
            rf'Number\s*\(\s*{re.escape(param)}\s*\)',
            safe_var,
            code,
        )
        code = re.sub(
            rf'parseInt\s*\(\s*{re.escape(param)}\s*(?:,\s*10\s*)?\)',
            safe_var,
            code,
        )

        # Step 2: Re-find useParams position (may have shifted from replacements)
        new_params_match = re.search(
            r'const\s*\{\s*[^}]+\}\s*=\s*useParams(?:<[^>]*>)?\s*\(\s*\)',
            code,
        )
        if not new_params_match:
            continue

        # Step 3: Insert guard AFTER replacements (so parseInt here won't be replaced)
        useParams_line_end = new_params_match.end()
        guard_code = (
            f"\n  // Auto-guard: validate route param before use\n"
            f"  const {safe_var} = {param} ? parseInt({param}, 10) : NaN;\n"
            f"  if (!{param} || isNaN({safe_var})) {{\n"
            f"    return <div className=\"p-8 text-center text-red-500\">Invalid or missing ID</div>;\n"
            f"  }}"
        )

        code = code[:useParams_line_end] + guard_code + code[useParams_line_end:]
        fixes += 1

    return code, fixes


# ---------------------------------------------------------------------------
# Fix 2: Array state initialized without default
# ---------------------------------------------------------------------------

def _fix_array_state_init(code: str) -> tuple[str, int]:
    """Fix useState<SomeType[]>() → useState<SomeType[]>([])"""
    # Match useState<Something[]>() with empty parens (no default value)
    pattern = r'(useState<[^>]*\[\]>)\(\s*\)'
    replacement = r'\1([])'

    new_code, n = re.subn(pattern, replacement, code)
    return new_code, n


# ---------------------------------------------------------------------------
# Fix 3: Unsafe .map/.filter/.find on potentially undefined
# ---------------------------------------------------------------------------

def _fix_unsafe_array_methods(code: str) -> tuple[str, int]:
    """Add optional chaining or fallback for common array method patterns.

    Transforms:
        data.map(...)     →  (data ?? []).map(...)
        response.data.map →  (response.data ?? []).map

    Only for variables that could be undefined (from state or API responses).
    """
    fixes = 0

    # Pattern: variable.map/filter/find/forEach without prior null check
    # We target specific known-risky patterns:

    # 1. response.data.map/filter (API response could be undefined)
    for method in ["map", "filter", "find", "forEach", "reduce"]:
        pattern = rf'(response\.data)\s*\.{method}\s*\('
        replacement = rf'(\1 ?? []).{method}('
        new_code, n = re.subn(pattern, replacement, code)
        if n:
            code = new_code
            fixes += n

    # 2. State variables used with .map that were set from API
    # Find: someVar.map( where someVar is from useState
    state_vars = re.findall(r'const\s*\[(\w+),\s*set\w+\]\s*=\s*useState', code)
    for var in state_vars:
        for method in ["map", "filter", "find", "forEach"]:
            # Only fix if the variable is used with .method( and not already guarded
            pattern = rf'(?<!\?\.\s*)(?<!\?\s*\.)\b({re.escape(var)})\s*\.{method}\s*\('
            # Check if already has guard like (var ?? []).map or var?.map
            already_safe = re.search(
                rf'\(\s*{re.escape(var)}\s*\?\?\s*\[\]\s*\)\.{method}\s*\('
                rf'|{re.escape(var)}\s*\?\.\s*{method}\s*\(',
                code,
            )
            if already_safe:
                continue

            # Check if it's an array type (from useState<X[]>)
            is_array = re.search(
                rf'const\s*\[{re.escape(var)},\s*set\w+\]\s*=\s*useState<[^>]*\[\]>',
                code,
            )
            if not is_array:
                continue

            new_code = re.sub(
                rf'\b({re.escape(var)})\s*\.{method}\s*\(',
                rf'(\1 ?? []).{method}(',
                code,
            )
            if new_code != code:
                code = new_code
                fixes += 1

    return code, fixes


# ---------------------------------------------------------------------------
# Fix 4: localStorage without null check
# ---------------------------------------------------------------------------

def _fix_localstorage_null(code: str) -> tuple[str, int]:
    """Ensure localStorage.getItem results are checked for null.

    Transforms:
        const token = localStorage.getItem("token");
        // ... used directly without check
    Into:
        const token = localStorage.getItem("token");
        if (!token) { /* handle null */ }
    """
    fixes = 0

    # Find localStorage.getItem assignments
    for match in re.finditer(
        r'(?:const|let)\s+(\w+)\s*=\s*localStorage\.getItem\s*\(\s*["\'][^"\']+["\']\s*\)',
        code,
    ):
        var_name = match.group(1)
        line_end = match.end()

        # Check if there's already a null check after this line
        after_code = code[line_end:line_end + 300]
        has_check = re.search(
            rf'if\s*\(\s*!{re.escape(var_name)}\s*\)|'
            rf'{re.escape(var_name)}\s*\?\?|'
            rf'{re.escape(var_name)}\s*&&|'
            rf'if\s*\(\s*{re.escape(var_name)}\s*===?\s*null',
            after_code,
        )
        if has_check:
            continue

        # Check if the variable is used in a way that would crash on null
        used_dangerously = re.search(
            rf'{re.escape(var_name)}\s*\.',
            after_code,
        )
        if not used_dangerously:
            continue

        # Add a null check right after the assignment
        null_check = f'\n  if (!{var_name}) {{ console.warn("{var_name} not found in localStorage"); return; }}'
        code = code[:line_end] + null_check + code[line_end:]
        fixes += 1

    return code, fixes


# ---------------------------------------------------------------------------
# Fix 5: useEffect with async call but no try/catch
# ---------------------------------------------------------------------------

def _fix_useeffect_error_handling(code: str) -> tuple[str, int]:
    """Ensure async operations inside useEffect have try/catch.

    This is a lighter fix — we only add try/catch around bare await calls
    inside useEffect that don't already have one.
    """
    fixes = 0

    # Find useEffect blocks with await but no try keyword
    # This is a simplified check — we look for the pattern:
    # useEffect(() => { ... await ... }, [])  without 'try' nearby
    for match in re.finditer(
        r'useEffect\s*\(\s*\(\s*\)\s*=>\s*\{',
        code,
    ):
        # Find the matching closing brace (simplified: count braces)
        start = match.end()
        depth = 1
        pos = start
        while pos < len(code) and depth > 0:
            if code[pos] == '{':
                depth += 1
            elif code[pos] == '}':
                depth -= 1
            pos += 1

        effect_body = code[start:pos - 1]

        # Check if it has an await but no try
        if 'await ' in effect_body and 'try' not in effect_body:
            # The effect has unprotected async calls
            # We wrap the inner function call with try/catch
            # Find the inner async function
            inner_match = re.search(
                r'(const\s+\w+\s*=\s*async\s*\(\s*\)\s*=>\s*\{)(.*?)(\}\s*;?\s*\n\s*\w+\(\))',
                effect_body,
                re.DOTALL,
            )
            if inner_match:
                inner_body = inner_match.group(2)
                if 'try' not in inner_body:
                    new_inner = (
                        inner_match.group(1)
                        + "\n      try {"
                        + inner_body
                        + "\n      } catch (err) { console.error(err); }"
                        + inner_match.group(3)
                    )
                    new_effect_body = (
                        effect_body[:inner_match.start()]
                        + new_inner
                        + effect_body[inner_match.end():]
                    )
                    code = code[:start] + new_effect_body + code[pos - 1:]
                    fixes += 1

    return code, fixes
