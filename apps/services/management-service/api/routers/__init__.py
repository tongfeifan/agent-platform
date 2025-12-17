from fastapi import APIRouter

from api.routers import agents, hello, permissions, users, workspaces

api_router = APIRouter()

api_router.include_router(hello.router, prefix="/api", tags=["hello"])
api_router.include_router(users.router, prefix="/api/users", tags=["users"])
api_router.include_router(workspaces.router, prefix="/api/workspaces", tags=["workspaces"])
api_router.include_router(agents.router, prefix="/api/agents", tags=["agents"])
api_router.include_router(permissions.router, prefix="/api", tags=["permissions"])

