FROM python:3.12-alpine AS base

# 安装 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# 复制 workspace 配置文件
COPY pyproject.toml uv.lock ./
COPY packages/common ./packages/common
COPY apps/services/management-service ./apps/services/management-service

# 使用 uv 安装依赖（workspace 模式，frozen 使用 lock 文件）
RUN uv sync --frozen --no-dev

# 设置工作目录
WORKDIR /app/apps/services/management-service

# 设置 PYTHONPATH 以支持 workspace 导入
ENV PYTHONPATH=/app

EXPOSE 8000

# 使用 uv run 启动服务
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

