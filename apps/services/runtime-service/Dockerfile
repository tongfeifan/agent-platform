# NOTE:
# runtime-service depends on `langgraph-checkpoint-sqlite` -> `sqlite-vec`.
# `sqlite-vec` does NOT ship musllinux (Alpine) wheels, so it cannot be installed on python:alpine.
# Use a glibc-based image so manylinux wheels work.
FROM python:3.12-slim AS base

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY packages/common ./packages/common
COPY apps/services/runtime-service ./apps/services/runtime-service

# 切换到 runtime-service 目录，uv 会自动识别 workspace 并安装该项目及其所有依赖（包括 uvicorn 和 common）
WORKDIR /app/apps/services/runtime-service
RUN uv sync --frozen --no-dev

ENV PYTHONPATH=/app

# 云托管探针会在启动阶段频繁探测端口；migration 可能阻塞 lifespan 导致端口未监听从而被重启
ENV DB_MIGRATIONS_MODE=background

# 日志级别（CloudBase 控制台收集 stdout/stderr；这里确保 INFO 级别能看到关键排障信息）
ENV LOG_LEVEL=INFO

# 将虚拟环境的 bin 目录添加到 PATH
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8001

# 直接使用虚拟环境中的 uvicorn，避免 uv run 重新同步
# 开启 access log，方便定位 4xx/5xx 的请求路径/状态码
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001", "--log-level", "info", "--access-log"]

