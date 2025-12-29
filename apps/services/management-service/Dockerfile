FROM python:3.12-alpine AS base

# 安装 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# 复制 workspace 配置文件
COPY pyproject.toml uv.lock ./
COPY packages/common ./packages/common
COPY apps/services/management-service ./apps/services/management-service

# 切换到 management-service 目录，uv 会自动识别 workspace 并安装该项目及其所有依赖（包括 uvicorn 和 common）
WORKDIR /app/apps/services/management-service
RUN uv sync --frozen --no-dev

# 设置 PYTHONPATH 以支持 workspace 导入
ENV PYTHONPATH=/app

# 云托管探针会在启动阶段频繁探测端口；migration 可能阻塞 lifespan 导致端口未监听从而被重启
ENV DB_MIGRATIONS_MODE=background

# 日志级别（CloudBase 控制台收集 stdout/stderr；这里确保 INFO 级别能看到关键排障信息）
ENV LOG_LEVEL=INFO

# 将虚拟环境的 bin 目录添加到 PATH
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

# 直接使用虚拟环境中的 uvicorn，避免 uv run 重新同步
# 开启 access log，方便定位 4xx/5xx 的请求路径/状态码
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info", "--access-log"]

