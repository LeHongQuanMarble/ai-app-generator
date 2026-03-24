"""Project writer — writes generated code to disk with all scaffold files."""

from __future__ import annotations

import json
import os
import zipfile


def write_project(repo_path: str, generated_code: dict[str, str], architecture: dict) -> None:
    """Write all generated code files to disk with scaffold files."""
    os.makedirs(repo_path, exist_ok=True)

    # Write generated code files
    for filepath, code in generated_code.items():
        full_path = os.path.join(repo_path, filepath)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(code)

    # Write backend scaffold files
    _write_backend_scaffold(repo_path, generated_code)

    # Write frontend scaffold files
    has_frontend = any(f.startswith("frontend/") for f in generated_code)
    if has_frontend:
        _write_frontend_scaffold(repo_path, architecture)

    # Generate README
    _write_readme(repo_path, architecture, generated_code)


def _write_backend_scaffold(repo_path: str, generated_code: dict[str, str]) -> None:
    """Write all required backend scaffold files."""
    backend_dir = os.path.join(repo_path, "backend")
    os.makedirs(backend_dir, exist_ok=True)

    # requirements.txt
    _write_if_missing(os.path.join(backend_dir, "requirements.txt"),
        "fastapi\n"
        "uvicorn[standard]\n"
        "sqlalchemy\n"
        "pydantic\n"
        "pydantic-settings\n"
        "python-dotenv\n"
    )

    # __init__.py files for all Python packages
    backend_dirs = set()
    for filepath in generated_code:
        if filepath.startswith("backend/") and filepath.endswith(".py"):
            parts = filepath.split("/")
            for i in range(1, len(parts)):
                pkg_dir = "/".join(parts[:i])
                backend_dirs.add(pkg_dir)

    for pkg_dir in backend_dirs:
        init_path = os.path.join(repo_path, pkg_dir, "__init__.py")
        if not os.path.exists(init_path):
            os.makedirs(os.path.dirname(init_path), exist_ok=True)
            with open(init_path, "w") as f:
                f.write("")


def _write_frontend_scaffold(repo_path: str, architecture: dict) -> None:
    """Write all required frontend scaffold files (vite, tsconfig, tailwind, index.html)."""
    frontend_dir = os.path.join(repo_path, "frontend")
    os.makedirs(frontend_dir, exist_ok=True)

    app_name = architecture.get("app_name", "web-app")

    # package.json
    package = {
        "name": app_name,
        "private": True,
        "version": "0.1.0",
        "type": "module",
        "scripts": {
            "dev": "vite",
            "build": "tsc && vite build",
            "preview": "vite preview",
        },
        "dependencies": {
            "react": "^18.2.0",
            "react-dom": "^18.2.0",
            "react-router-dom": "^6.20.0",
            "axios": "^1.7.0",
            "lucide-react": "^0.294.0",
        },
        "devDependencies": {
            "@types/react": "^18.2.43",
            "@types/react-dom": "^18.2.17",
            "@vitejs/plugin-react": "^4.2.1",
            "autoprefixer": "^10.4.16",
            "postcss": "^8.4.32",
            "tailwindcss": "^3.3.6",
            "typescript": "^5.2.2",
            "vite": "^5.0.8",
        },
    }
    _write_if_missing(os.path.join(frontend_dir, "package.json"),
                      json.dumps(package, indent=2))

    # vite.config.ts
    _write_if_missing(os.path.join(frontend_dir, "vite.config.ts"),
        'import { defineConfig } from "vite";\n'
        'import react from "@vitejs/plugin-react";\n'
        "\n"
        "export default defineConfig({\n"
        "  plugins: [react()],\n"
        "  server: {\n"
        "    port: 5173,\n"
        "    proxy: {\n"
        '      "/api": {\n'
        '        target: "http://localhost:8000",\n'
        "        changeOrigin: true,\n"
        "      },\n"
        "    },\n"
        "  },\n"
        "});\n"
    )

    # tsconfig.json
    tsconfig = {
        "compilerOptions": {
            "target": "ES2020",
            "useDefineForClassFields": True,
            "lib": ["ES2020", "DOM", "DOM.Iterable"],
            "module": "ESNext",
            "skipLibCheck": True,
            "moduleResolution": "bundler",
            "allowImportingTsExtensions": True,
            "resolveJsonModule": True,
            "isolatedModules": True,
            "noEmit": True,
            "jsx": "react-jsx",
            "strict": True,
            "noUnusedLocals": False,
            "noUnusedParameters": False,
            "noFallthroughCasesInSwitch": True,
        },
        "include": ["src"],
        "references": [{"path": "./tsconfig.node.json"}],
    }
    _write_if_missing(os.path.join(frontend_dir, "tsconfig.json"),
                      json.dumps(tsconfig, indent=2))

    # tsconfig.node.json
    tsconfig_node = {
        "compilerOptions": {
            "composite": True,
            "skipLibCheck": True,
            "module": "ESNext",
            "moduleResolution": "bundler",
            "allowSyntheticDefaultImports": True,
        },
        "include": ["vite.config.ts"],
    }
    _write_if_missing(os.path.join(frontend_dir, "tsconfig.node.json"),
                      json.dumps(tsconfig_node, indent=2))

    # tailwind.config.js
    _write_if_missing(os.path.join(frontend_dir, "tailwind.config.js"),
        '/** @type {import("tailwindcss").Config} */\n'
        "export default {\n"
        "  content: [\n"
        '    "./index.html",\n'
        '    "./src/**/*.{js,ts,jsx,tsx}",\n'
        "  ],\n"
        "  theme: {\n"
        "    extend: {},\n"
        "  },\n"
        "  plugins: [],\n"
        "};\n"
    )

    # postcss.config.js
    _write_if_missing(os.path.join(frontend_dir, "postcss.config.js"),
        "export default {\n"
        "  plugins: {\n"
        "    tailwindcss: {},\n"
        "    autoprefixer: {},\n"
        "  },\n"
        "};\n"
    )

    # index.html
    _write_if_missing(os.path.join(frontend_dir, "index.html"),
        '<!doctype html>\n'
        '<html lang="en">\n'
        "  <head>\n"
        '    <meta charset="UTF-8" />\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"    <title>{app_name}</title>\n"
        "  </head>\n"
        "  <body>\n"
        '    <div id="root"></div>\n'
        '    <script type="module" src="/src/main.tsx"></script>\n'
        "  </body>\n"
        "</html>\n"
    )

    # src/main.tsx
    src_dir = os.path.join(frontend_dir, "src")
    os.makedirs(src_dir, exist_ok=True)
    _write_if_missing(os.path.join(src_dir, "main.tsx"),
        'import { StrictMode } from "react";\n'
        'import { createRoot } from "react-dom/client";\n'
        'import App from "./App";\n'
        'import "./index.css";\n'
        "\n"
        'createRoot(document.getElementById("root")!).render(\n'
        "  <StrictMode>\n"
        "    <App />\n"
        "  </StrictMode>\n"
        ");\n"
    )

    # src/index.css (with Tailwind directives)
    _write_if_missing(os.path.join(src_dir, "index.css"),
        "@tailwind base;\n"
        "@tailwind components;\n"
        "@tailwind utilities;\n"
        "\n"
        "body {\n"
        "  margin: 0;\n"
        "  font-family: Inter, system-ui, sans-serif;\n"
        "}\n"
    )


def _write_readme(repo_path: str, architecture: dict, generated_code: dict) -> None:
    readme_path = os.path.join(repo_path, "README.md")
    app_name = architecture.get("app_name", "Web App")
    description = architecture.get("description", "Generated web application")

    backend_files = [f for f in generated_code if f.startswith("backend/")]
    frontend_files = [f for f in generated_code if f.startswith("frontend/")]

    with open(readme_path, "w") as f:
        f.write(f"# {app_name}\n\n")
        f.write(f"{description}\n\n")
        f.write("## Setup\n\n")
        f.write("### Backend\n")
        f.write("```bash\ncd backend\npip install -r requirements.txt\nuvicorn app.main:application --reload --port 8000\n```\n\n")
        if frontend_files:
            f.write("### Frontend\n")
            f.write("```bash\ncd frontend\nnpm install\nnpm run dev\n```\n\n")
        f.write(f"## Files\n\n")
        f.write(f"- Backend: {len(backend_files)} files\n")
        f.write(f"- Frontend: {len(frontend_files)} files\n")


def _write_if_missing(path: str, content: str) -> None:
    """Write a scaffold file — always overwrite to keep configs up to date.

    Scaffold files (package.json, tsconfig, tailwind, etc.) are managed by the
    pipeline and should always reflect the latest expected state.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def create_zip(repo_path: str, zip_path: str) -> None:
    """Create a ZIP archive of the project."""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d not in (".git", "venv", "node_modules", "__pycache__")]
            for fname in files:
                full_path = os.path.join(root, fname)
                arcname = os.path.relpath(full_path, os.path.dirname(repo_path))
                zf.write(full_path, arcname)
