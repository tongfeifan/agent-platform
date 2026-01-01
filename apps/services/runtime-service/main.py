import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import api_router
from api.middleware import AuthMiddleware, RequestLoggingMiddleware, PUBLIC_PATHS
from packages.common.config.env import load_env
from packages.common.database.init_db import init_db
from packages.common.utils.fastapi_bootstrap import (
    create_migration_lifespan,
    init_sentry_from_env,
    install_unhandled_exception_handler,
)
from packages.common.utils.http_logging import setup_http_logging
from packages.common.utils.logging_config import setup_logging
from packages.common.utils.trace_id_middleware import TraceIdMiddleware
from services.proxy_utils import clean_invalid_proxies

# 在导入其他模块之前加载环境变量
load_env()

# 初始化全局日志（包含每日滚动文件）
setup_logging("runtime-service")

# 初始化全局 HTTP 调用日志
setup_http_logging()

# 清除或修复代理配置（避免代理配置错误导致 LLM API 调用失败）
clean_invalid_proxies(use_logger=False)

# 配置 LangSmith tracing middleware（如果启用了 LangSmith）
if os.getenv("LANGCHAIN_API_KEY") and os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true":
    try:
        from langsmith.middleware import TracingMiddleware
        # TracingMiddleware 将在后续添加到 app
        _langsmith_enabled = True
    except ImportError:
        _langsmith_enabled = False
else:
    _langsmith_enabled = False

# ---- Logging (CloudBase 云托管只收集 stdout/stderr；确保我们把关键日志打出来) ----
# - 默认 FastAPI 不会打印 access log（这是 uvicorn 的功能）
# - 未捕获异常如果没 logger.exception，容器日志里往往看不到 traceback
# 已通过 setup_logging() 完成配置

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Agent Platform Runtime Service",
    description="Runtime service for running published agents",
    version="0.1.0",
    lifespan=create_migration_lifespan(init_db=init_db, logger=logger),
)

init_sentry_from_env(dsn_env_vars=("SENTRY_DSN_RUNTIME", "SENTRY_DSN"))
install_unhandled_exception_handler(app=app, logger=logger)

# ---- OpenAPI: add HTTP Bearer security for non-public routes ----
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    from fastapi.openapi.utils import get_openapi

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    openapi_schema.setdefault("components", {}).setdefault("securitySchemes", {})["HTTPBearer"] = {
        "type": "http",
        "scheme": "bearer",
    }

    for path, path_item in openapi_schema.get("paths", {}).items():
        # 与 middleware 的公开路径判定保持一致：以 normalized_path（去尾 /）匹配
        normalized_path = path.rstrip("/")
        if normalized_path in {p.rstrip("/") for p in PUBLIC_PATHS}:
            continue
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "put", "delete", "patch"} and isinstance(operation, dict):
                operation["security"] = [{"HTTPBearer": []}]

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# 配置 CORS 中间件（必须在注册路由之前）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源，生产环境应配置具体域名
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有 HTTP 方法（包括 OPTIONS）
    allow_headers=["*"],  # 允许所有请求头
)

# 添加认证中间件（必须在注册路由之前）
app.add_middleware(AuthMiddleware)
# 添加请求日志中间件（包装在认证中间件外层）
app.add_middleware(RequestLoggingMiddleware)

# 配置 LangSmith tracing middleware（如果启用了 LangSmith）
if _langsmith_enabled:
    app.add_middleware(TracingMiddleware)

# 添加 trace_id 中间件（最外层）
app.add_middleware(TraceIdMiddleware)

# 注册路由
app.include_router(api_router)


@app.get("/")
async def root() -> dict[str, str]:
    """根路径"""
    return {"message": "Agent Platform Runtime Service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001, log_config=None)
