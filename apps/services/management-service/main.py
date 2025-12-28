import asyncio
from contextlib import asynccontextmanager

import logging
import os
from fastapi import FastAPI
from fastapi.security import HTTPBearer

from api.middleware import AuthMiddleware
from api.routers import api_router
from packages.common.config.env import load_env
from packages.common.database.init_db import init_db

# 在导入其他模块之前加载环境变量
load_env()

# 定义安全方案（用于OpenAPI文档）
security_scheme = HTTPBearer()

logger = logging.getLogger(__name__)


async def _run_init_db_in_background() -> None:
    try:
        await asyncio.to_thread(init_db)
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
        asyncio.create_task(_run_init_db_in_background())
    else:
        init_db()
    yield
    # 关闭时的清理工作（如果需要）


app = FastAPI(
    title="Agent Platform",
    description="Agent Platform API",
    version="0.1.0",
    lifespan=lifespan,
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
            "bearerFormat": "JWT",
            "description": "在请求头中传递JWT token，格式: Authorization: Bearer <token>",
        }
    }
    
    # 为需要认证的路径添加安全要求（除了公开路径）
    public_paths = {
        "/",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/api/management/users/register",
        "/api/management/users/login",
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

# 注册路由
app.include_router(api_router)


@app.get("/")
async def root() -> dict[str, str]:
    """根路径"""
    return {"message": "Agent Platform API"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
