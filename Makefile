.PHONY: install dev management runtime frontend test help

# 项目根目录
ROOT_DIR := $(shell pwd)

# 服务目录
MANAGEMENT_DIR = apps/services/management-service
RUNTIME_DIR = apps/services/runtime-service
COMMON_DIR = packages/common
FRONTEND_DIR = apps/frontend

help:
	@echo "Available commands:"
	@echo "  make install      - Install all dependencies"
	@echo "  make dev          - Start management and runtime services in development mode"
	@echo "  make management   - Start management service"
	@echo "  make runtime      - Start runtime service"
	@echo "  make frontend     - Start frontend server"
	@echo "  make test         - Run tests"
	@echo "  make docs         - Generate API documentation for all services"
	@echo "  make docs-management - Generate API documentation for management service"
	@echo "  make docs-runtime    - Generate API documentation for runtime service"
	@echo "  make clean-frontend-api - Clean generated frontend API code"
	@echo "  make generate-frontend-api - Generate frontend API code from OpenAPI docs (force regenerate)"

# 安装所有依赖
install:
	@echo "Installing all dependencies (workspace mode)..."
	uv sync
	@if [ -d "$(FRONTEND_DIR)" ] && [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		echo "Installing frontend dependencies..."; \
		cd $(FRONTEND_DIR) && npm install; \
	fi

# 开发模式（同时启动管理服务和运行服务）
dev:
	@echo "Starting development servers..."
	make -j2 management runtime

# 启动管理服务
management:
	@echo "Starting management service..."
	cd $(MANAGEMENT_DIR) && env PYTHONPATH=$(ROOT_DIR) uv run python main.py

# 启动运行服务
runtime:
	@echo "Starting runtime service..."
	cd $(RUNTIME_DIR) && env PYTHONPATH=$(ROOT_DIR) uv run python main.py

# 启动前端
frontend:
	@if [ -d "$(FRONTEND_DIR)" ] && [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		echo "Starting frontend server..."; \
		cd $(FRONTEND_DIR) && npm run dev; \
	else \
		echo "Frontend not configured yet"; \
	fi

# 运行测试
test:
	@echo "Running management service tests..."
	cd $(MANAGEMENT_DIR) && env UV_CACHE_DIR=$(ROOT_DIR)/.uv-cache uv run pytest tests/ -v || echo "No tests configured yet"
	@echo "Running runtime service tests..."
	cd $(RUNTIME_DIR) && env UV_CACHE_DIR=$(ROOT_DIR)/.uv-cache uv run pytest || echo "No tests configured yet"
	@if [ -d "$(FRONTEND_DIR)" ] && [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		echo "Running frontend tests..."; \
		cd $(FRONTEND_DIR) && npm test || echo "No tests configured yet"; \
	fi

# 从根目录运行测试（推荐）
test-from-root:
	@echo "Running all tests from root..."
	env UV_CACHE_DIR=$(ROOT_DIR)/.uv-cache uv run pytest apps/services/management-service/tests/ -v

# 生成API文档
docs:
	@echo "Generating API documentation for all services..."
	uv run python scripts/generate_docs.py all

docs-management:
	@echo "Generating API documentation for management service..."
	uv run python scripts/generate_docs.py management

docs-runtime:
	@echo "Generating API documentation for runtime service..."
	uv run python scripts/generate_docs.py runtime

# 清理前端生成的API代码
clean-frontend-api:
	@echo "Cleaning generated frontend API code..."
	@if [ -d "$(FRONTEND_DIR)" ] && [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		cd $(FRONTEND_DIR) && npx orval --clean --config ../../orval.config.js || true; \
		echo "Cleaned generated API files"; \
	fi

# 生成前端API代码（强制重新生成）
generate-frontend-api: clean-frontend-api
	@echo "Generating frontend API code from OpenAPI docs..."
	@if [ -d "$(FRONTEND_DIR)" ] && [ -f "$(FRONTEND_DIR)/package.json" ]; then \
		cd $(FRONTEND_DIR) && npm run generate:api; \
	else \
		echo "Frontend not configured yet"; \
	fi
