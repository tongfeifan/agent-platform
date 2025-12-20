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
make frontend     # Start frontend server (port 3000)
make test         # Run tests for all services
make test-from-root # Run tests from root directory (recommended)
make docs         # Generate API documentation for all services
make docs-management # Generate API documentation for management service
make docs-runtime    # Generate API documentation for runtime service
make generate-frontend-api # Generate frontend API code from OpenAPI docs
make help         # Show all available commands
```

**Note**: The frontend is a Vite/React/TypeScript/Ant Design application that proxies `/api` to `http://localhost:8000` (management service). It uses Orval to generate TypeScript API clients and React Query hooks from OpenAPI specifications.

## Project Structure

```
agent-platform/
├── apps/
│   ├── services/
│   │   ├── management-service/   # FastAPI app, main entry: main.py
│   │   └── runtime-service/      # FastAPI app, main entry: main.py
│   └── frontend/                 # Vite/React/TypeScript frontend (port 3000)
├── packages/
│   └── common/                   # Shared database code
│       ├── database/             # Database connection and session management
│       ├── models/               # SQLAlchemy models (Base, User, Workspace, Agent)
│       ├── repositories/         # Data access layer
│       └── schemas/              # Pydantic schemas
├── pyproject.toml                # Workspace configuration (uv)
├── uv.lock                       # Dependency lock file
├── docs/                         # OpenAPI specifications
│   ├── management-service/openapi.json
│   └── runtime-service/openapi.json
├── orval.config.js               # API client generation configuration
└── Makefile                      # Development commands
```

## Key Architectural Details

### Database Configuration
- Both services import `from packages.common.database.init_db import init_db`
- Database initialized automatically on startup via FastAPI lifespan
- Default SQLite database file (`agent_platform.db`) located in `packages/common/` directory
- All services share the same database file for communication
- For production, set `DATABASE_URL` environment variable to use PostgreSQL
- Models defined in `packages/common/models/` with SQLAlchemy `Base` class
- Database migration scripts are in `scripts/` directory (e.g., `migrate_add_is_personal.py`)

### Environment Variables Configuration
- Environment variables are managed in `packages/common/.env` file
- Copy `packages/common/.env.example` to `packages/common/.env` and configure your values
- Environment variables are automatically loaded on service startup via `packages.common.config.env.load_env()`
- Both services call `load_env()` at the start of their `main.py` files
- Available configuration options:
  - `DATABASE_URL`: Database connection string (defaults to SQLite in `packages/common/`)
  - `DEFAULT_LLM_PROVIDER`: Default LLM provider (openai, anthropic, volcengine)
  - `DEFAULT_LLM_MODEL`: Default LLM model name
  - `DEFAULT_LLM_API_KEY`: Default LLM API key (optional)
  - `OPENAI_API_KEY`: OpenAI API key
  - `ANTHROPIC_API_KEY`: Anthropic API key
  - `AGENT_CACHE_MAX_SIZE`: Agent cache maximum size (Runtime Service)
  - `AGENT_CACHE_TTL_SECONDS`: Agent cache TTL in seconds (Runtime Service)
  - `LANGCHAIN_API_KEY`: LangSmith API key for tracing (optional, get from https://smith.langchain.com/)
  - `LANGCHAIN_TRACING_V2`: Enable LangSmith tracing (set to "true" to enable, default: "false")
  - `LANGCHAIN_PROJECT`: LangSmith project name (optional)
  - `LANGCHAIN_ENDPOINT`: LangSmith API endpoint (optional, default: https://api.smith.langchain.com)

### API Client Generation (Orval)
- Frontend uses [Orval](https://orval.dev/) to generate TypeScript API clients and React Query hooks from OpenAPI specifications
- Configuration in root `orval.config.js` defines two targets: `management` and `runtime`
- Generated code located in `apps/frontend/src/api/{management,runtime}/`
- Regenerate API clients: `make generate-frontend-api` or `npm run generate:api` in frontend directory
- OpenAPI specs are generated via `make docs` and saved to `docs/` directory

### Service Communication
- Services do not call each other's APIs directly
- Communication through shared database (common package)
- Runtime service reads published agents from database

### Service Configuration
- **Management Service (port 8000)**: JWT authentication middleware, public routes for `/api/users/register` and `/api/users/login`
- **Runtime Service (port 8001)**: CORS middleware enabled (allow all origins in development), LangSmith tracing middleware (conditional on `LANGCHAIN_TRACING_V2`)
- Both services load environment variables via `packages.common.config.env.load_env()` on startup
- Database initialized via `packages.common.database.init_db.init_db()` in FastAPI lifespan

### Testing
- Uses pytest with pytest-asyncio for async tests
- Each service has `pytest.ini` configuration; runtime service includes `asyncio_mode = auto`
- Run tests from root: `make test-from-root` (recommended)
- Each service has its own `tests/` directory with `conftest.py` for fixtures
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
5. **Environment Variables**: Managed in `packages/common/.env` file
   - Copy `packages/common/.env.example` to `packages/common/.env` and configure
   - Environment variables are automatically loaded on service startup
   - See `packages/common/.env.example` for available configuration options

6. **API Development Workflow**:
   - **Regular APIs**: Follow the pattern: backend implementation → OpenAPI generation → frontend API client generation
     1. Implement backend endpoints in FastAPI with proper Pydantic schemas
     2. Generate OpenAPI specs via `make docs` (saves to `docs/` directory)
     3. Generate frontend TypeScript API clients via `make generate-frontend-api` (uses Orval to create React Query hooks)
   - **Ant Design/X-SDK Provider APIs**: These are handled differently as direct provider integrations rather than through the standard OpenAPI workflow

## Missing Infrastructure

The project currently lacks:
- Linting/formatting configuration (black, isort, flake8, mypy)
- Docker/docker-compose setup
- CI/CD configuration
- Production deployment configuration