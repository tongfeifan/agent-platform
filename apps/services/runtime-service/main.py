from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routers import api_router
from packages.common.database.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化数据库
    init_db()
    yield
    # 关闭时的清理工作（如果需要）


app = FastAPI(
    title="Agent Platform Runtime Service",
    description="Runtime service for running published agents",
    version="0.1.0",
    lifespan=lifespan,
)

# 注册路由
app.include_router(api_router)


@app.get("/")
async def root() -> dict[str, str]:
    """根路径"""
    return {"message": "Agent Platform Runtime Service"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

