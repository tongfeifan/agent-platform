# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Agent Platform is a Python 3.12+ monorepo using uv workspace with two FastAPI microservices:
- **Management Service** (`apps/services/management-service/`): Agent management, configuration, development, publishing (port 8000)
- **Runtime Service** (`apps/services/runtime-service/`): Runs published agents (port 8001)
- **Common Package** (`packages/common/`): Shared database models, repositories, schemas, and database connection

**Note**: Project documentation in README.md is primarily in Chinese.

Services communicate via shared SQLite database (development) with PostgreSQL readiness.

## Development Commands

All common tasks are managed via the root `Makefile`:

```bash
make install      # Install all dependencies (uv sync)
make dev          # Start both management and runtime services in parallel
make management   # Start management service on port 8000
make runtime      # Start runtime service on port 8001
make frontend     # Start frontend server (not yet configured)
make test         # Run tests for all services
make test-from-root # Run tests from root directory (recommended)
make help         # Show all available commands
```

**Note**: The frontend directory contains placeholder documentation for a Vite/React/TypeScript/Ant Design frontend that proxies `/api` to `http://localhost:8000`. The frontend is not yet implemented.

## Project Structure

```
agent-platform/
├── apps/
│   ├── services/
│   │   ├── management-service/   # FastAPI app, main entry: main.py
│   │   └── runtime-service/      # FastAPI app, main entry: main.py
│   └── frontend/                 # Frontend placeholder
├── packages/
│   └── common/                   # Shared database code
│       ├── database/             # Database connection and session management
│       ├── models/               # SQLAlchemy models (Base, User, Workspace, Agent)
│       ├── repositories/         # Data access layer
│       └── schemas/              # Pydantic schemas
├── pyproject.toml                # Workspace configuration (uv)
├── uv.lock                       # Dependency lock file
└── Makefile                      # Development commands
```

## Key Architectural Details

### Database Configuration
- Both services import `from packages.common.database.init_db import init_db`
- Database initialized automatically on startup via FastAPI lifespan
- Default SQLite database file (`agent_platform.db`) created in the current working directory of each service
- For true database sharing between services, set `DATABASE_URL` to an absolute path or use PostgreSQL
- Models defined in `packages/common/models/` with SQLAlchemy `Base` class

### Service Communication
- Services do not call each other's APIs directly
- Communication through shared database (common package)
- Runtime service reads published agents from database

### Testing
- Uses pytest with pytest-asyncio for async tests
- Run tests from root: `make test-from-root` (recommended)
- Each service may have its own `tests/` directory
- Run tests for a specific service:
  ```bash
  cd apps/services/management-service && uv run pytest tests/ -v
  cd apps/services/runtime-service && uv run pytest
  ```
- Run a specific test file:
  ```bash
  uv run pytest apps/services/management-service/tests/test_users.py -v
  ```

### Dependency Management
- Uses uv with workspace mode defined in root `pyproject.toml`
- Workspace members: `packages/common`, `apps/services/management-service`, `apps/services/runtime-service`
- Install all dependencies: `uv sync` or `make install`

## API Endpoints

### Management Service (port 8000)
- `/api/users` - User management
- `/api/workspaces` - Workspace management
- `/api/agents` - Agent management
- `/api/agents/{id}/publish` - Publish agent
- `/api/agents/{id}/unpublish` - Unpublish agent

### Runtime Service (port 8001)
- `/api/agents/published` - List published agents
- `/api/agents/{id}` - Get published agent details
- `/api/agents/{id}/run` - Run agent

## Development Notes

1. **New Dependencies**: Add to respective service's `pyproject.toml`, then run `make install`
2. **Database Changes**: Update models in `packages/common/models/`, both services will use updated schema on restart
3. **Shared Code**: Place cross-service utilities in `packages/common/`
4. **Service-Specific Code**: Keep within respective service directory
5. **Environment Variables**: Currently only `DATABASE_URL` (defaults to SQLite)

## Missing Infrastructure

The project currently lacks:
- Linting/formatting configuration (black, isort, flake8, mypy)
- Docker/docker-compose setup
- CI/CD configuration
- Production deployment configuration
- Frontend implementation