# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Agent Platform is a Python 3.12+ monorepo using uv workspace with two FastAPI microservices:
- **Management Service** (`apps/services/management-service/`): Agent management, configuration, development, publishing (port 8000)
- **Runtime Service** (`apps/services/runtime-service/`): Runs published agents (port 8001)
- **Common Package** (`packages/common/`): Shared database models, repositories, schemas, and database connection

**Note**: Project documentation in README.md is primarily in Chinese and may be outdated (e.g., frontend is fully implemented).

Services communicate via shared SQLite database (development) with MySQL readiness for production.

## Development Commands

All common tasks are managed via the root `Makefile`:

```bash
make install      # Install all dependencies (uv sync + npm install)
make dev          # Start both management and runtime services in parallel
make management   # Start management service on port 8000
make runtime      # Start runtime service on port 8001
make frontend     # Start frontend server (port 3000)
make test         # Run tests for all services
make test-from-root # Run tests from root directory (recommended)
make docs         # Generate API documentation for all services
make docs-management # Generate API documentation for management service
make docs-runtime    # Generate API documentation for runtime service
make clean-frontend-api # Clean generated frontend API code
make generate-frontend-api # Generate frontend API code from OpenAPI docs (force regenerate)
make help         # Show all available commands
```

**Note**: The frontend is a Vite/React/TypeScript/Ant Design application that proxies `/api/management` to `http://localhost:8000` and `/api/runtime` to `http://localhost:8001`. It uses Orval to generate TypeScript API clients and React Query hooks from OpenAPI specifications.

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
│       ├── config/               # Environment variable management
│       ├── database/             # Database connection and session management
│       ├── models/               # SQLAlchemy models (Base, User, Workspace, Agent, AgentVersion, ChatMessage)
│       ├── repositories/         # Data access layer
│       └── schemas/              # Pydantic schemas
├── pyproject.toml                # Workspace configuration (uv)
├── uv.lock                       # Dependency lock file
├── docs/                         # OpenAPI specifications
│   ├── management-service/openapi.json
│   └── runtime-service/openapi.json
├── scripts/                      # Database migration scripts
├── orval.config.js               # API client generation configuration
└── Makefile                      # Development commands
```

## Key Architectural Details

### Database Configuration
- Both services import `from packages.common.database.init_db import init_db`
- Database initialized automatically on startup via FastAPI lifespan
- Default SQLite database file (`agent_platform.db`) located in `packages/common/` directory
- All services share the same database file for communication
- For production, set `DATABASE_URL` environment variable to use MySQL (format: `mysql://user:password@host:port/dbname`)
- Models defined in `packages/common/models/` with SQLAlchemy `Base` class
- Database migration scripts are in `scripts/` directory (e.g., `migrate_add_agent_version.py`, `migrate_add_chat_message_table.py`)

### Environment Variables Configuration
- Environment variables are managed in `packages/common/.env` file
- Copy `packages/common/.env.example` to `packages/common/.env` and configure your values
- Environment variables are automatically loaded on service startup via `packages.common.config.env.load_env()`
- Both services call `load_env()` at the start of their `main.py` files
- **Note**: Some environment variables in the actual `.env` file may use `LANGSMITH_` prefix, but code references use `LANGCHAIN_` prefix
- Available configuration options:
  - `DATABASE_URL`: Database connection string (defaults to SQLite in `packages/common/`, production format: `mysql://user:password@host:port/dbname`)
  - `DEFAULT_LLM_PROVIDER`: Default LLM provider (openai, anthropic, volcengine)
  - `DEFAULT_LLM_MODEL`: Default LLM model name
  - `DEFAULT_LLM_API_KEY`: Default LLM API key (optional, can also be set in agent config)
  - `OPENAI_API_KEY`: OpenAI API key
  - `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN`: Anthropic API key or auth token
  - `ANTHROPIC_BASE_URL`: Custom Anthropic API endpoint (optional, for DeepSeek via Anthropic API)
  - `AGENT_CACHE_MAX_SIZE`: Agent cache maximum size (Runtime Service, default: 100)
  - `AGENT_CACHE_TTL_SECONDS`: Agent cache TTL in seconds (Runtime Service, default: 3600)
  - **LangSmith Tracing** (code uses `LANGCHAIN_` prefix, config may use `LANGSMITH_`):
    - `LANGCHAIN_API_KEY`: LangSmith API key for tracing (optional, get from https://smith.langchain.com/)
    - `LANGCHAIN_TRACING_V2`: Enable LangSmith tracing (set to "true" to enable, default: "false")
    - `LANGCHAIN_PROJECT`: LangSmith project name (optional)
    - `LANGCHAIN_ENDPOINT`: LangSmith API endpoint (optional, default: https://api.smith.langchain.com)

### API Client Generation (Orval)
- Frontend uses [Orval](https://orval.dev/) to generate TypeScript API clients and React Query hooks from OpenAPI specifications
- Configuration in root `orval.config.js` defines two targets: `management` and `runtime`
- Generated code located in `apps/frontend/src/api/{management,runtime}/`
- Regenerate API clients: `make generate-frontend-api` or `npm run generate:api` in frontend directory
- Watch mode: `npm run generate:api:watch` (auto‑regenerates when OpenAPI specs change)
- Clean generated files: `make clean-frontend-api` or `npm run clean:api`
- OpenAPI specs are generated via `make docs` and saved to `docs/` directory

### Service Communication
- Services do not call each other's APIs directly
- Communication through shared database (common package)
- Runtime service reads published agents from database

### Service Configuration
- **Management Service (port 8000)**: JWT authentication middleware, public routes for `/api/management/users/register` and `/api/management/users/login`
- **Runtime Service (port 8001)**: CORS middleware enabled (allow all origins in development), LangSmith tracing middleware (conditional on `LANGCHAIN_TRACING_V2`)
- Both services load environment variables via `packages.common.config.env.load_env()` on startup
- Database initialized via `packages.common.database.init_db.init_db()` in FastAPI lifespan

### API Patterns
- **Authentication**: JWT token-based authentication with middleware (`api/middleware.py` in management service)
- **Authorization**: Workspace-based permissions with roles (VIEWER, DEVELOPER, OWNER)
- **Route Prefixing**: `/api/management` for management service, `/api/runtime` for runtime service
- **Dependency Injection**: Database sessions injected via FastAPI `Depends()` with `api/dependencies.py`
- **Streaming Responses**: Chat endpoints use Server-Sent Events (SSE) with `StreamingResponse`
- **Error Handling**: Consistent HTTP exception patterns with appropriate status codes
- **Validation**: Pydantic schemas for request/response validation
- **Documentation**: OpenAPI specs generated via `make docs` and served at `/docs` endpoints

### Runtime Service Implementation Details
- **Modular Architecture**: Refactored into specialized modules:
  - `ChatService` (aliased as `AgentRuntimeService`): Main orchestration service coordinating chat flow, message persistence
  - `AgentExecutor`: Loads agent configurations, creates agent instances, manages agent caching
  - `LLMAdapter` (replaces `deepagents_adapter.py`): Creates LLM instances, tools, subagents, and deepagents from configurations
  - `AgentInstanceCache`: Thread-safe LRU cache with TTL validation and config timestamp checking
  - `StreamEventProcessor`: Processes LangGraph stream events (`updates`, `messages`, `values`)
  - `StreamState`: Tracks streaming state, accumulates text, and orders execution steps
  - `MessageFormatter`: Formats assistant messages with execution steps for display
  - `ProxyUtils`: Cleans invalid proxy configurations to prevent LLM API call failures
- **Agent Caching**: LRU cache with configurable size and TTL; cache keys include `(agent_id, version, mode)` for isolation
- **Configuration Loading**: Dual-mode support:
  - `mode="published"`: Loads frozen configuration from `AgentVersion` snapshot
  - `mode="debug"`: Loads editable configuration from `Agent.config`
- **DeepAgents Integration**: Uses LangGraph and DeepAgents library for agent execution
- **Checkpointer Configuration**: Supports `MemorySaver` (default for SQLite) and `PyMySQLSaver` (for MySQL) for conversation state persistence
- **Tool Creation**: Dynamically creates tools from agent configuration with proper parameter validation
- **Subagent Support**: Creates nested agent graphs from subagent configurations
- **Streaming Architecture**: Asynchronous streaming with Server-Sent Events (SSE), processes multiple stream modes simultaneously
- **Error Recovery**: Automatic proxy cleanup when proxy-related errors are detected during execution
- **State Management**: `StreamState` maintains conversation context and execution steps for final message formatting

### Frontend Architecture
- **Technology Stack**: Vite + React 19 + TypeScript + Ant Design 6.x
- **State Management**: React Query for API state, Context API for app state (AuthContext, WorkspaceContext)
- **Routing**: React Router DOM with protected routes and nested routing
- **API Integration**: Generated TypeScript clients via Orval from OpenAPI specs, custom axios instance with auth headers
- **Component Structure**:
  - `pages/`: Top-level page components (LoginPage, RegisterPage, DashboardPage, AgentDetailPage, etc.)
  - `components/`: Reusable UI components organized by domain (agent, workspace, auth, layout)
  - `api/`: Generated API clients and React Query hooks (`management/`, `runtime/` subdirectories)
  - `routes/`: Route definitions with nested layouts and protected routes
  - `contexts/`: React Context providers for authentication and workspace state
- **Development**: Hot reload with Vite, API proxies configured in `vite.config.ts`

### Frontend Proxy Configuration
- Frontend development server (`vite`) proxies API requests:
  - `/api/management/*` → `http://localhost:8000`
  - `/api/runtime/*` → `http://localhost:8001`
- Configuration in `apps/frontend/vite.config.ts`

### Agent Version Management
- Implements true versioning with configuration snapshots on publish (see `VERSION_MANAGEMENT_IMPLEMENTATION.md`)
- Publishing creates an `AgentVersion` record that freezes the configuration
- Editing an agent’s configuration does not affect published versions
- Runtime service supports two modes:
  - `mode="published"` (default): uses the frozen published configuration
  - `mode="debug"`: uses the current editable configuration for debugging
- Cache keys incorporate `(agent_id, version, mode)` to isolate cached instances

### Chat Message System
- Chat messages are stored in `chat_messages` table with `ChatMessage` model
- Supports tracking conversation threads and message history
- Runtime service chat endpoints store messages automatically

### Migration Scripts
- Located in `scripts/` directory
- Run manually when database schema changes (no automatic migration framework)
- Examples:
  - `migrate_add_agent_version.py`: adds agent versioning support
  - `migrate_add_chat_message_table.py`: adds chat message table
  - `migrate_add_config_name_description.py`: adds name/description fields to agent config
  - `migrate_add_is_personal.py`: adds personal workspace flag
- Run with `python scripts/migrate_add_agent_version.py` (ensure services are stopped)

### Testing Patterns
- **Test Database**: In-memory SQLite database for isolated testing
- **Test Fixtures**: Comprehensive fixtures in `conftest.py` for users, workspaces, agents, permissions
- **Proxy Environment**: Clear proxy environment fixture to prevent LLM API call interference
- **Async Testing**: Runtime service uses `pytest-asyncio` with `asyncio_mode = auto`
- **Service Layer Testing**: Tests focus on service layer rather than API endpoints
- **Mocking Strategy**: Minimal mocking, focuses on integration testing with real database
- **Test Organization**: Tests organized by domain (users, workspaces, agents, permissions)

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

### Code Organization Patterns
- **Service Layer Pattern**: Both services follow service layer pattern (`services/` directory) separating business logic from API routes
- **Repository Pattern**: Data access encapsulated in repository classes (`packages/common/repositories/`) with base CRUD operations
- **Schema Validation**: Pydantic schemas for request/response validation and serialization
- **Configuration Management**: Centralized configuration in `packages/common/config/` with environment variable loading
- **Model Relationships**: SQLAlchemy relationships defined in models with proper backrefs and cascades
- **Transaction Management**: Database sessions managed via FastAPI dependency injection with automatic cleanup
- **Migration Scripts**: Manual migration scripts in `scripts/` directory with versioned naming

### Dependency Management
- Uses uv with workspace mode defined in root `pyproject.toml`
- Workspace members: `packages/common`, `apps/services/management-service`, `apps/services/runtime-service`
- Install all dependencies: `uv sync` or `make install`

## API Endpoints

### Management Service (port 8000) – prefix `/api/management`
- `/users` - User management (register, login, CRUD)
- `/workspaces` - Workspace management
- `/agents` - Agent management (create, update, publish, unpublish)
- `/permissions` - Permission management

### Runtime Service (port 8001) – prefix `/api/runtime`
- `/agents/published` - List published agents
- `/agents/{id}` - Get published agent details
- `/agents/{id}/chat` - Chat with agent (streaming response, supports `mode` parameter)
- `/agents/{id}/chathistory` - Get chat history for a thread

## Development Notes

1. **New Dependencies**: Add to respective service's `pyproject.toml`, then run `make install`
2. **Database Changes**: Update models in `packages/common/models/`, create migration script in `scripts/`, both services will use updated schema after migration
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

7. **Development Setup**:
   - The Makefile sets `PYTHONPATH=$(ROOT_DIR)` when running services to ensure proper module resolution
   - Frontend development server proxies API requests to avoid CORS issues
   - Database migrations must be run manually when models change (stop services first)
   - Test fixtures provide pre-configured data for integration testing

## Missing Infrastructure

The project currently lacks:
- Linting/formatting configuration (black, isort, flake8, mypy)
- Docker/docker-compose setup
- CI/CD configuration
- Production deployment configuration