# AI App Generator — Multi-Agent System

A multi-agent system that generates complete full-stack web applications (FastAPI + React) from natural language descriptions. Describe what you want, and a team of AI agents designs, codes, tests, documents, and deploys your application.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Agent Team](#agent-team)
- [Pipeline Flow](#pipeline-flow)
- [Safety Nets (Deterministic Fixers)](#safety-nets-deterministic-fixers)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Frontend Dashboard](#frontend-dashboard)
- [Generated Application Stack](#generated-application-stack)
- [API Reference](#api-reference)

---

## Overview

This system takes a natural language description of a web application and produces a fully functional, deployable project with:

- A **FastAPI** backend with SQLAlchemy models, REST routes, and services
- A **React + TypeScript** frontend with Tailwind CSS
- **Unit tests** (pytest)
- **Documentation** (README, C4 architecture diagrams)
- **CI/CD** (GitHub Actions workflow)
- **Docker** configuration (Dockerfile + docker-compose)
- A **Git repository** with clean commit history per sprint

The generation is orchestrated by a LangGraph state machine that coordinates 8 specialized AI agents working in sprint-based increments, with multiple layers of deterministic validation and auto-correction.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                        │
│                                                             │
│  Chat │ Pipeline │ Sprints │ Architecture │ Code │ Docs     │
│                                                             │
│         WebSocket (real-time agent events)                  │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   Backend (FastAPI)                          │
│                                                             │
│  REST API (/api/sessions, /api/config, /api/health)         │
│  WebSocket (/ws/chat)                                       │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              LangGraph Pipeline                       │  │
│  │                                                       │  │
│  │  Architect → Sprint Planner → [Sprint Loop] →         │  │
│  │  Test Agent → Finalize → Doc Agent → DevOps           │  │
│  │                                                       │  │
│  │  Sprint Loop:                                         │  │
│  │    Backend Dev → API Contract →      │  │
│  │    Frontend Dev → Frontend Guard → Import Resolver →  │  │
│  │    API Coherence → Consistency Checker → Reviewer     │  │
│  │    → (Fix loop if errors) → Git Commit                │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                             │
│  LLM Provider: OpenRouter (DeepSeek V3, Qwen3, Llama, ...) │
└─────────────────────────────────────────────────────────────┘
```

---

## Agent Team

| Agent | Role | LLM |
|-------|------|-----|
| **Architect** | Analyses specs, produces product backlog (epics, user stories) and full technical architecture (entities, modules, file specs, pages, endpoints) | Code Model |
| **Sprint Planner** | Breaks architecture into ordered sprints with dependency management | Main Model |
| **Backend Dev** | Generates Python/FastAPI code (models, routes, services) from architecture file specs | Code Model |
| **Frontend Dev** | Generates React/TypeScript pages and components from architecture page specs and API contract | Code Model |
| **QA Engineer** | Runs compilation checks (Python import + Vite build), validates API path coherence, cross-file consistency | Deterministic |
| **Test Engineer** | Generates and runs pytest unit tests against the generated backend | Code Model |
| **DevOps** | Git init, GitHub repo creation, per-sprint commits, CI/CD workflow, Docker configuration | Deterministic |
| **Doc Writer** | Generates README, C4 architecture diagrams (context, container, component), technical documentation | Main Model |

### LLM Configuration

Two model roles are used, configurable at runtime from the UI:

- **Code Model**: Used by agents that generate code (Architect, Backend Dev, Frontend Dev, Test Agent). Default: `deepseek/deepseek-chat-v3-0324`
- **Main Model**: Used by agents that do planning/analysis (Sprint Planner, Reviewer, Doc Agent). Default: `deepseek/deepseek-chat-v3-0324`

All models run through **OpenRouter**, supporting any open-source model available on the platform.

---

## Pipeline Flow

The pipeline uses LangGraph's `StateGraph` with conditional edges for fix loops:

```
                          ┌─────────────┐
                          │  Architect   │
                          │ (specs →     │
                          │  backlog +   │
                          │  architecture│
                          └──────┬───────┘
                                 │
                          ┌──────▼───────┐
                          │Sprint Planner│
                          └──────┬───────┘
                                 │
                          ┌──────▼───────┐
                          │ Project Setup│
                          │ + DevOps Init│
                          └──────┬───────┘
                                 │
              ┌──────────────────▼──────────────────────┐
              │            SPRINT LOOP                   │
              │                                          │
              │  Setup → Backend Dev → Python Imports →  │
              │  API Contract → Frontend Dev →           │
              │  Frontend Guard → Import Resolver →      │
              │  API Coherence → Consistency Check →     │
              │  Reviewer ──┬── (errors) → Fix → ──┐    │
              │             │                      │    │
              │             │   (retry max 3x) ◄───┘    │
              │             │                           │
              │             └── (ok) → Git Commit ──────┤
              │                                          │
              │  ◄── Next sprint if more ────────────────┘
              │
              └──────────────────┬──────────────────────┘
                                 │ (all sprints done)
                          ┌──────▼───────┐
                          │  Test Agent  │
                          │  (generate & │
                          │   run tests) │
                          └──────┬───────┘
                                 │
                   ┌─────────────┼─────────────┐
                   │             │              │
            ┌──────▼──────┐     │       ┌──────▼──────┐
            │   Fix Code  │◄────┘       │  Finalize   │
            │ (max 3x)    │────►        │  + Doc Agent│
            └─────────────┘             │  + DevOps   │
                                        │    Finalize │
                                        └─────────────┘
```

### Fix Loops

- **Compilation fix loop** (per sprint): If the Reviewer detects compilation errors, the code is sent back to the fix agent, then re-validated through all deterministic fixers before the Reviewer checks again. Max 3 iterations.
- **Test fix loop** (after all sprints): If tests fail, the fix agent corrects the code and tests are re-run directly. Max 3 iterations. Tests are generated once and reused across retries.

---

## Safety Nets (Deterministic Fixers)

These run after every code generation and after every fix, without LLM calls:

| Fixer | What it does |
|-------|-------------|
| **API Contract Builder** | Parses backend routes to build a structured API contract (method, path, handler) shared with the Frontend Dev |
| **Frontend Safeguard** | Auto-fixes: useParams guards (NaN prevention), array state initialization, unsafe `.map()`/`.filter()` on non-arrays, localStorage null checks, useEffect error handling |
| **Import Resolver** | Ensures frontend components import from correct paths |
| **API Coherence Checker** | Cross-references frontend API calls against backend endpoints, suggests fixes for path mismatches (handles TypeScript generics, `include_router` patterns, query string normalization) |
| **Consistency Checker** | 5 cross-file checks: SQLAlchemy column references, TypeScript type imports, missing route pages, API function imports, relationship model imports |

---

## Tech Stack

### This Application (the generator)

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, LangGraph, LangChain |
| Frontend | React 18, TypeScript, Tailwind CSS, Vite |
| State Management | Zustand |
| LLM Provider | OpenRouter (any open-source model) |
| Real-time | WebSocket |

### Generated Applications

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, SQLAlchemy, SQLite |
| Frontend | React, TypeScript, Tailwind CSS, Vite |
| Testing | pytest, httpx (TestClient) |
| CI/CD | GitHub Actions |
| Containers | Docker, docker-compose |

---

## Project Structure

```
multi-agent-system/
├── backend/
│   ├── app/
│   │   ├── agents/               # AI agents (LLM-based)
│   │   │   ├── architect.py      # Product analysis + architecture design
│   │   │   ├── sprint_planner.py # Sprint breakdown
│   │   │   ├── backend_dev.py    # Python/FastAPI code generation
│   │   │   ├── frontend_dev.py   # React/TypeScript code generation
│   │   │   ├── reviewer.py       # Compilation checker
│   │   │   ├── test_agent.py     # Test generation & execution
│   │   │   ├── doc_agent.py      # Documentation generation (C4 diagrams)
│   │   │   ├── devops_agent.py   # Git, GitHub, CI/CD, Docker
│   │   │   └── llm.py            # LLM factory (OpenRouter)
│   │   ├── tools/                # Deterministic fixers (no LLM)
│   │   │   ├── api_coherence.py  # API path cross-referencing
│   │   │   ├── consistency_checker.py  # Cross-file validation
│   │   │   └── frontend_safeguard.py   # React auto-fixer
│   │   ├── graph/
│   │   │   ├── pipeline.py       # LangGraph state machine
│   │   │   └── runner.py         # Pipeline execution
│   │   ├── models/
│   │   │   ├── state.py          # ProjectState TypedDict
│   │   │   └── schemas.py        # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── session.py        # In-memory session storage
│   │   │   ├── tracing.py        # Real-time trace logger (WebSocket)
│   │   │   └── project_writer.py # File writer + ZIP creation
│   │   ├── config.py             # Runtime-mutable LLM configuration
│   │   └── main.py               # FastAPI app + WebSocket endpoint
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── layout/           # Sidebar, Header, DashboardLayout
│   │   │   ├── chat/             # Chat interface + agent activity
│   │   │   ├── pipeline/         # Team-based pipeline visualization
│   │   │   ├── sprints/          # Kanban sprint board
│   │   │   ├── architecture/     # Entity, module, page viewers
│   │   │   ├── code/             # File explorer + syntax highlighting
│   │   │   ├── docs/             # Markdown renderer
│   │   │   ├── settings/         # LLM model & temperature config
│   │   │   └── project/          # File tree, file viewer, download
│   │   ├── store/
│   │   │   └── useProjectStore.ts # Zustand global state
│   │   ├── hooks/
│   │   │   ├── useChat.ts        # Chat logic + WebSocket dispatch
│   │   │   └── useWebSocket.ts   # WebSocket connection management
│   │   ├── types/
│   │   │   └── index.ts          # TypeScript interfaces
│   │   ├── App.tsx               # Router configuration
│   │   └── main.tsx              # Entry point
│   ├── config.ts               # API/WS URL config (dev vs Docker)
│   ├── package.json
│   ├── Dockerfile              # Multi-stage build (Node → Nginx)
│   ├── nginx.conf              # Reverse proxy (API + WebSocket → backend)
│   └── index.html
├── docker-compose.yml            # Full app orchestration
├── output/                       # Generated projects are written here
└── README.md
```

---

## Installation

### Prerequisites

- Docker & Docker Compose (recommended), **or**:
  - Python 3.11+
  - Node.js 20+
- An [OpenRouter](https://openrouter.ai/) API key
- (Optional) [GitHub CLI](https://cli.github.com/) (`gh`) for automatic repo creation

### Option 1: Docker (recommended)

```bash
# 1. Configure environment
cp backend/.env.example backend/.env
# Edit backend/.env and add your OPENROUTER_API_KEY

# 2. Build and run
docker-compose up --build

# → App available at http://localhost
```

### Option 2: Manual

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

---

## Configuration

### Environment Variables

Create a `backend/.env` file:

```env
OPENROUTER_API_KEY=sk-or-v1-your-key-here
CODE_MODEL=deepseek/deepseek-chat-v3-0324
MAIN_MODEL=deepseek/deepseek-chat-v3-0324
```

### Runtime Configuration

Models and temperature can be changed at runtime from the **Settings** panel in the UI (gear icon in the header), or via the API:

```bash
# Get current config
curl http://localhost:8000/api/config

# Update models
curl -X PUT http://localhost:8000/api/config \
  -H "Content-Type: application/json" \
  -d '{"code_model": "qwen/qwen3-235b-a22b", "temperature": 0.2}'
```

### Available Open-Source Models

| Model | Category | Pricing (in/out per 1M tokens) |
|-------|----------|-------------------------------|
| DeepSeek V3 (0324) | Code | $0.50 / $1.50 |
| DeepSeek R1 | Reasoning | $0.50 / $3.00 |
| Qwen3 235B | General | $0.20 / $0.60 |
| Qwen3 32B | General | $0.08 / $0.18 |
| Qwen 2.5 Coder 32B | Code | $0.08 / $0.18 |
| Llama 3.3 70B | General | $0.10 / $0.13 |
| Llama 4 Maverick | General | $0.20 / $0.60 |
| Mistral Small 3.1 24B | General | $0.10 / $0.30 |
| Codestral | Code | $0.30 / $0.90 |
| Gemma 3 27B | General | $0.10 / $0.20 |

---

## Usage

### With Docker

```bash
docker-compose up --build
```

Open **http://localhost** in your browser.

### Without Docker

```bash
# Terminal 1 — Backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

### Generate an Application

1. Open the **Chat** tab
2. Describe the application you want to build in natural language, for example:

   > A task management application with projects and tasks. Each project has a name and description. Each task belongs to a project and has a title, description, status (todo/in-progress/done), and priority (low/medium/high). I want to be able to create, edit, and delete both projects and tasks. The dashboard should show project statistics.

3. Watch the **Pipeline** tab to see your team of agents working in real-time
4. Browse the **Architecture** tab to see the technical design
5. Check the **Sprints** tab to follow sprint progress
6. Explore the generated **Code** in the file browser
7. Read the generated **Docs** (README, C4 diagrams)
8. Click the **GitHub** button in the header to access the repository
9. Click **Download ZIP** to get the full project

### Run the Generated Application

```bash
cd output/<app-name>

# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:application --reload --port 8000

# Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

Or use Docker:

```bash
cd output/<app-name>
docker-compose up --build
```

---

## Frontend Dashboard

The dashboard has 6 views accessible from the sidebar:

| View | Description |
|------|-------------|
| **Chat** | Natural language input + assistant responses + live agent activity feed |
| **Pipeline** | Team-based visualization with 8 agent cards showing real-time status, current action, and sub-step progress |
| **Sprints** | Kanban board with 3 columns (Done / In Progress / Upcoming), sprint goals, modules, and pages |
| **Architecture** | Interactive view of entities (with fields and relationships), modules (with endpoints), pages (with API calls), tech stack, and product backlog |
| **Code** | File tree explorer with syntax-highlighted code viewer |
| **Docs** | Rendered markdown documentation with tab navigation |

---

## API Reference

### REST Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/config` | Get current LLM config + available models |
| PUT | `/api/config` | Update LLM config (code_model, main_model, temperature) |
| GET | `/api/sessions` | List all sessions |
| GET | `/api/sessions/{id}/state` | Get full session state (architecture, sprints, backlog) |
| GET | `/api/sessions/{id}/files` | List generated files |
| GET | `/api/sessions/{id}/files/{path}` | Get file content |
| GET | `/api/sessions/{id}/download` | Download project as ZIP |

### WebSocket

**Endpoint**: `ws://localhost:8000/ws/chat`

**Client → Server**:
```json
{ "type": "user_message", "content": "app description..." }
```

**Server → Client**:
```json
{ "type": "chat_message", "role": "assistant", "content": "..." }
{ "type": "agent_event", "agent": "Architect", "phase": "Plan", "message": "...", "elapsed_seconds": 12.3 }
{ "type": "generation_complete", "session_id": "abc123", "files_count": 42, "github_url": "https://github.com/..." }
{ "type": "error", "message": "..." }
```

