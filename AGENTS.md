# Repository Guidelines

## Project Structure & Module Organization

This repo is a monorepo managed with a root `Makefile` and a `uv` Python workspace.

- `apps/services/management-service/`: FastAPI management service (entrypoint `main.py`, port 8000)
- `apps/services/runtime-service/`: FastAPI runtime service (entrypoint `main.py`, port 8001)
- `packages/common/`: shared database package (SQLAlchemy models, repositories, schemas, env loading)
- `apps/frontend/`: Vite + React + TypeScript frontend (API clients generated via Orval)
- `docs/`: generated OpenAPI specs used for client generation
- `scripts/`: utility scripts (e.g., docs generation / migrations)

Keep API routers in `api/`, business logic in `services/`, and Pydantic models in `schemas/`. Shared DB changes belong in `packages/common/`.

## Build, Test, and Development Commands

- `make install`: install Python deps via `uv sync` and frontend deps via `npm install` (if present).
- `make dev`: run management + runtime services in parallel.
- `make management` / `make runtime`: run a single service locally.
- `make frontend`: run the frontend dev server (if configured).
- `make test`: run pytest suites for both services (and frontend tests if added).
- `make docs`: generate OpenAPI docs for all services.
- `make generate-frontend-api`: regenerate frontend API clients from OpenAPI via Orval.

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
