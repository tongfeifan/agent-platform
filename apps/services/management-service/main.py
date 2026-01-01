import asyncio
from contextlib import asynccontextmanager

import logging
import os
from fastapi import FastAPI
from fastapi.security import HTTPBearer
from fastapi import Request
from fastapi.responses import JSONResponse
import sentry_sdk

from api.middleware import AuthMiddleware, RequestLoggingMiddleware
from api.routers import api_router
from packages.common.config.env import load_env
from packages.common.database.init_db import init_db
from packages.common.utils.http_logging import setup_http_logging
from packages.common.utils.logging_config import setup_logging

# 在导入其他模块之前加载环境变量
load_env()

# 初始化全局日志（包含每日滚动文件）
setup_logging("management-service")

# 初始化全局 HTTP 调用日志
setup_http_logging()

# Sentry
sentry_sdk.init(
    dsn="https://920d5bafc520af4032d3ebc85bf3277d@o4510633783459840.ingest.us.sentry.io/4510633796173824",
    # Add data like request headers and IP for users,
    # see https://docs.sentry.io/platforms/python/data-management/data-collected/ for more info
    send_default_pii=True,
)

# ---- Logging (CloudBase 云托管只收集 stdout/stderr；确保我们把关键日志打出来) ----
# 说明：
# - 仅有“启动/迁移”日志是正常的：FastAPI 默认不会为每个请求打印 access log，也不会自动打印你代码里返回的 500。
# - 这里统一配置 root logger，并加全局异常处理器，保证任何未捕获异常都有 traceback。
# 已通过 setup_logging() 完成配置

# 定义安全方案（用于OpenAPI文档）
security_scheme = HTTPBearer()

logger = logging.getLogger(__name__)


async def _run_init_db_in_background() -> None:
    try:
        await asyncio.to_thread(init_db)
        logger.info("Database initialization (migrations) finished")
    except Exception:
        logger.exception("Database initialization (migrations) failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    # - blocking: 在启动阶段完成 migration（默认，适合本地开发）
    # - background: 后台执行 migration，避免探针在 migration 期间因端口未监听而重启容器（适合云托管）
    migrations_mode = os.getenv("DB_MIGRATIONS_MODE", "blocking").strip().lower()
    if migrations_mode in {"background", "async", "non-blocking", "nonblocking"}:
        logger.info("DB migrations mode=background (will run in background task)")
        asyncio.create_task(_run_init_db_in_background())
    else:
        logger.info("DB migrations mode=blocking (will run before startup completes)")
        init_db()
    yield
    # 关闭时的清理工作（如果需要）


app = FastAPI(
    title="Agent Platform",
    description="Agent Platform API",
    version="0.1.0",
    lifespan=lifespan,
)

# 记录未捕获异常（否则很多 500 只会变成“Internal Server Error”，容器日志里看不到 traceback）
@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": f"Internal Server Error: {type(exc).__name__}",
            "message": str(exc),
            "path": request.url.path,
            "method": request.method
        }
    )

# 配置OpenAPI文档中的安全方案
app.openapi_schema = None  # 清除缓存，强制重新生成


def custom_openapi():
    """自定义OpenAPI schema，添加安全方案"""
    if app.openapi_schema:
        return app.openapi_schema
    
    from fastapi.openapi.utils import get_openapi
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # 添加安全方案定义
    openapi_schema["components"]["securitySchemes"] = {
        "HTTPBearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "CloudBase accessToken",
            "description": "在请求头中传递 CloudBase accessToken，格式: Authorization: Bearer <accessToken>",
        }
    }
    
    # 为需要认证的路径添加安全要求（除了公开路径）
    public_paths = {
        "/",
        "/docs",
        "/redoc",
        "/openapi.json",
    }
    
    for path, path_item in openapi_schema["paths"].items():
        if path not in public_paths:
            for method in ["get", "post", "put", "delete", "patch"]:
                if method in path_item:
                    path_item[method]["security"] = [{"HTTPBearer": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# 添加认证中间件（必须在注册路由之前）
app.add_middleware(AuthMiddleware)
# 添加请求日志中间件（包装在认证中间件外层）
app.add_middleware(RequestLoggingMiddleware)

# 注册路由
app.include_router(api_router)


@app.get("/")
async def root() -> dict[str, str]:
    """根路径"""
    return {"message": "Agent Platform API"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=None)
