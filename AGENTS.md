# Repository Guidelines

## Project Structure & Module Organization

This repo is a monorepo managed with a root `Makefile` and a `uv` Python workspace.

## High-Level Architecture (Where to Look First)

The system is split into two FastAPI services + one shared Python package:

- **Management service (port 8000)**: “control plane” APIs (CRUD/config/publish). Most admin-style operations live here.
- **Runtime service (port 8001)**: “data plane” APIs for executing/running published agents (chat/run/streaming).
- **Shared package (`packages/common/`)**: config loading, DB models/migrations, repositories, and shared schemas/utilities used by both services.

Typical flow:

- Frontend calls **management-service** to create/update workspaces, users/permissions, and define/publish agents.
- Frontend (or other clients) calls **runtime-service** to execute published agents; runtime uses shared DB code from `packages/common/`.

Directory overview:

- `apps/services/management-service/`: FastAPI management service (entrypoint `main.py`, port 8000)
- `apps/services/runtime-service/`: FastAPI runtime service (entrypoint `main.py`, port 8001)
- `packages/common/`: shared database package (SQLAlchemy models, repositories, schemas, env loading)
- `apps/frontend/`: Vite + React + TypeScript frontend (API clients generated via Orval)
- `docs/`: generated OpenAPI specs used for client generation
- `scripts/`: utility scripts (e.g., docs generation / migrations)

Keep API routers in `api/`, business logic in `services/`, and Pydantic models in `schemas/`. Shared DB changes belong in `packages/common/`.

### Practical Code Map (Fast Navigation)

When you need to change something, start here:

- **Management API endpoints**: `apps/services/management-service/api/routers/` (e.g., `agents.py`, `workspaces.py`, `users.py`, `permissions.py`)
- **Management business logic**: `apps/services/management-service/services/` (e.g., `agent_service.py`, `publish_service.py`)
- **Runtime API endpoints**: `apps/services/runtime-service/api/routers/` (e.g., `agents.py`)
- **Runtime execution logic**: `apps/services/runtime-service/services/` (e.g., `chat_service.py`, `agent_executor.py`, `llm_adapter.py`, streaming helpers)
- **Auth & request logging**:
  - Management: `apps/services/management-service/api/middleware.py`
  - Runtime: `apps/services/runtime-service/api/middleware.py`
- **Service bootstrap (migrations/logging/trace_id/Sentry)**:
  - Lifespan + global exception handler: `packages/common/utils/fastapi_bootstrap.py`
  - Logging + HTTP call logging: `packages/common/utils/logging_config.py`, `packages/common/utils/http_logging.py`
  - Trace id: `packages/common/utils/trace_id_middleware.py`
- **Shared DB + migrations**:
  - Models: `packages/common/models/`
  - Repositories: `packages/common/repositories/`
  - DB init/migrations entry: `packages/common/database/init_db.py`
  - Alembic: `packages/common/alembic/`
- **Shared config/env loading**: `packages/common/config/env.py` (called early in both services’ `main.py`)
- **OpenAPI docs generation**: `scripts/generate_docs.py` (outputs into `docs/`)

## Build, Test, and Development Commands

- `make install`: install Python deps via `uv sync` and frontend deps via `npm install` (if present).
- `make dev`: run management + runtime services in parallel.
- `make management` / `make runtime`: run a single service locally.
- `make frontend`: run the frontend dev server (if configured).
- `make test`: run pytest suites for both services (and frontend tests if added).
- `make docs`: generate OpenAPI docs for all services.
- `make generate-frontend-api`: regenerate frontend API clients from OpenAPI via Orval.

## Python Workspace & `uv` (How Python Actually Starts)

This repo uses `uv` to manage Python dependencies and to run commands in a locked, reproducible environment:

- **Install deps**: `uv sync` (reads `pyproject.toml` + `uv.lock`)
- **Run commands**: `uv run <command>` (executes with the workspace environment without manually activating a venv)

The root `Makefile` starts services like this (important details):

- It `cd`s into each service directory and runs `uv run python main.py`
- It sets `PYTHONPATH=$(ROOT_DIR)` so service code can import shared modules via `packages.*`

If you want to run without `make`, keep those constraints:

- From repo root:
  - `env PYTHONPATH=$(pwd) uv run python apps/services/management-service/main.py`
  - `env PYTHONPATH=$(pwd) uv run python apps/services/runtime-service/main.py`
- From the service directory (matches `make management` / `make runtime`):
  - `env PYTHONPATH=$(git rev-parse --show-toplevel) uv run python main.py` (or replace with an absolute repo-root path)

## Frontend Architecture (Quick Map)

Frontend is a Vite + React + TypeScript SPA, using React Router for routing, Ant Design for UI, and TanStack React Query for server state.

- **Entry**: `apps/frontend/index.html` + `apps/frontend/src/main.tsx`
  - `main.tsx` wires `QueryClientProvider` and renders `App`
- **App shell**: `apps/frontend/src/App.tsx`
  - Wraps `BrowserRouter`, `AuthProvider`, `WorkspaceProvider`, and `ErrorBoundary`
- **Routing**: `apps/frontend/src/routes/index.tsx`
  - Public: `/` (home), `/login`
  - Protected: `/management/*` and `/agents/:id/chat`
- **Pages**: `apps/frontend/src/pages/`
  - `pages/management/*`: dashboard/workspace/agent management
  - `pages/chat/*`: agent chat UI
  - `pages/auth/*`: login
- **UI components**: `apps/frontend/src/components/` (layout/sidebar/workspace/agent/chat/*)
- **Auth & workspace state** (app state): `apps/frontend/src/contexts/`
  - `AuthContext` stores token+user (persisted via `apps/frontend/src/utils/storage.ts`) and integrates CloudBase auth (`apps/frontend/src/utils/cloudbase.ts`)
  - `WorkspaceContext` stores current workspace selection and drives workspace-scoped queries
- **API layer (generated, do not hand-edit)**: `apps/frontend/src/api/`
  - Generated by Orval from `docs/` via `make generate-frontend-api`
  - Uses `apps/frontend/src/api/mutator.ts` (Axios instance) to attach `Authorization: Bearer <token>` and handle 401 redirects
- **Data fetching patterns**: `apps/frontend/src/hooks/`
  - Hooks wrap Orval-generated query/mutation hooks and manage cache invalidation (React Query)

## Business Domain Map (Fast “Where Is This?” Index)

Use this section as the first stop to locate code by business concept.

### Identity / Auth (CloudBase + Bearer token)

- **Backend**
  - Auth middleware:
    - `apps/services/management-service/api/middleware.py`
    - `apps/services/runtime-service/api/middleware.py`
  - CloudBase token verification + caching: `packages/common/auth/cloudbase_auth.py`
  - Management user mapping (CloudBase uid -> internal `User`): `apps/services/management-service/services/user_service.py`
  - “Who am I” API: `apps/services/management-service/api/routers/users.py` (`GET /api/management/users/me`)
  - User model/repo: `packages/common/models/user.py`, `packages/common/repositories/user_repository.py`
- **Frontend**
  - Login UI: `apps/frontend/src/pages/auth/LoginPage.tsx`, `apps/frontend/src/components/auth/LoginForm.tsx`
  - Auth state + persistence: `apps/frontend/src/contexts/AuthContext.tsx`, `apps/frontend/src/utils/storage.ts`
  - CloudBase SDK init: `apps/frontend/src/utils/cloudbase.ts`
  - Request auth header + 401 handling: `apps/frontend/src/api/mutator.ts`

### Workspaces (tenant / ownership boundary)

- **Backend (management-service)**
  - APIs: `apps/services/management-service/api/routers/workspaces.py` (`/api/management/workspaces`)
  - Business logic: `apps/services/management-service/services/workspace_service.py`
  - DB: `packages/common/models/workspace.py`, `packages/common/repositories/workspace_repository.py`
- **Frontend**
  - Workspace selection state: `apps/frontend/src/contexts/WorkspaceContext.tsx`
  - Workspace CRUD hook: `apps/frontend/src/hooks/useWorkspaces.ts`
  - Workspace pages/components: `apps/frontend/src/pages/management/WorkspaceEditPage.tsx`, `apps/frontend/src/components/workspace/*`

### Members / Roles / Permissions (OWNER/DEVELOPER/VIEWER)

- **Backend (management-service)**
  - APIs: `apps/services/management-service/api/routers/permissions.py` (`/api/management/workspaces/{id}/members`)
  - Business logic: `apps/services/management-service/services/permission_service.py`
  - DB: `packages/common/models/workspace_member.py`, `packages/common/repositories/workspace_member_repository.py`
- **Frontend**
  - Permission checks: `apps/frontend/src/hooks/usePermissions.ts`, `apps/frontend/src/components/permissions/PermissionGuard.tsx`
  - Member management: `apps/frontend/src/hooks/useWorkspaceMembers.ts`, `apps/frontend/src/components/workspace/WorkspaceMembersTable.tsx`, `apps/frontend/src/components/workspace/WorkspaceMemberAddModal.tsx`

### Agents (draft/editing/config)

- **Backend (management-service)**
  - APIs: `apps/services/management-service/api/routers/agents.py` (`/api/management/agents`)
  - Business logic: `apps/services/management-service/services/agent_service.py`
  - Schemas: `apps/services/management-service/schemas/agent.py`
  - Shared config schema: `packages/common/schemas/agent_config.py` (+ `packages/common/config/*` for merge/serialize)
  - DB: `packages/common/models/agent.py`, `packages/common/repositories/agent_repository.py`
- **Frontend**
  - Pages: `apps/frontend/src/pages/management/AgentCreatePage.tsx`, `apps/frontend/src/pages/management/AgentDetailPage.tsx`
  - Agent list/create/update hooks: `apps/frontend/src/hooks/useAgents.ts`
  - Config UI: `apps/frontend/src/components/agent/AgentConfigEditor.tsx` (+ related `apps/frontend/src/components/agent/*`)

### Publishing / Versioning (promote draft -> published snapshot)

- **Backend (management-service)**
  - Publish logic: `apps/services/management-service/services/publish_service.py`
  - DB snapshot: `packages/common/models/agent_version.py`, `packages/common/repositories/agent_version_repository.py`
  - Entry points: `apps/services/management-service/api/routers/agents.py` (publish/unpublish endpoints live here)
- **Frontend**
  - Publish/unpublish UI entry: `apps/frontend/src/pages/management/AgentDetailPage.tsx` (发布弹窗 + 取消发布)

### Runtime Execution / Chat / Threads (published vs debug)

- **Backend (runtime-service)**
  - APIs: `apps/services/runtime-service/api/routers/agents.py`
    - Published agents list: `GET /api/runtime/agents/published`
    - Chat (SSE): `POST /api/runtime/agents/{agent_id}/chat` (`mode: debug|published`)
    - Resumable chat runs: `POST /api/runtime/agents/{agent_id}/chat/runs` + `GET /api/runtime/chat/runs/{run_id}/events`
    - History: `GET /api/runtime/agents/{agent_id}/chathistory` (`mode` + `thread_id`)
    - Thread list: `GET /api/runtime/agents/{agent_id}/threads` (`mode`)
  - Orchestration: `apps/services/runtime-service/services/chat_service.py`
  - Resumable run worker: `apps/services/runtime-service/services/chat_run_worker.py`
  - Execution engine: `apps/services/runtime-service/services/agent_executor.py` (+ `llm_adapter.py`, streaming helpers)
  - DB: `packages/common/models/chat_message.py`, `packages/common/models/chat_thread.py`, `packages/common/models/chat_run.py`, `packages/common/models/chat_run_event.py` and corresponding repositories under `packages/common/repositories/`
- **Frontend**
  - End-user chat page: `apps/frontend/src/pages/chat/AgentChatPage.tsx` (thread selection + “开启新对话”)
  - Chat UI: `apps/frontend/src/components/agent/AgentChatV3.tsx`, `apps/frontend/src/components/chat/ChatThreadSidebar.tsx`
  - Runtime chat provider/utilities: `apps/frontend/src/lib/chat/*`
  - Runtime API clients (generated): `apps/frontend/src/api/runtime/*`

### API Docs / Client Generation

- OpenAPI generation: `scripts/generate_docs.py` (writes to `docs/`)
- Frontend client generation: `orval.config.js` + `make generate-frontend-api` (writes to `apps/frontend/src/api/`)

## Coding Style & Naming Conventions

- Python: 4-space indentation, `snake_case` for modules/functions, `PascalCase` for classes, prefer type hints on public APIs.
- Frontend: TypeScript-first; keep generated code in `apps/frontend/src/api/` unedited (regenerate instead).
- Keep changes scoped: service-specific code stays under its service; cross-service schema/model changes go in `packages/common/`.

## Testing Guidelines

- Framework: `pytest` (`pytest-asyncio` enabled for runtime service).
- Location: `apps/services/*/tests/`.
- Naming: `test_*.py`, `Test*` classes, `test_*` functions (see `pytest.ini`).
- Prefer adding tests alongside the service layer you change; reuse fixtures from `conftest.py`.

## Commit & Pull Request Guidelines

- Commits: use an imperative, action-oriented subject line (e.g., “Refactor …”, “Enhance …”, “Fix …”).
- PRs: describe motivation and approach, link issues, include API contract changes (regenerate `docs/` + client code), and add screenshots for UI changes in `apps/frontend/`.

## Security & Configuration Tips

- Local config: use `packages/common/.env.example` as the template; don’t commit secrets or API keys.
- Prod deploy notes and required env vars (e.g., `DATABASE_URL`, `JWT_SECRET_KEY`) are documented in `DEPLOY.md`.
- DB migrations: prefer generating migration files with tooling (e.g., Alembic under `packages/common/alembic/`) instead of hand-writing SQL/scripts.
