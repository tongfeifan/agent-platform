from fastapi import APIRouter

from api.routers import agents, hello, permissions, public, users, workspaces

api_router = APIRouter()

api_router.include_router(hello.router, prefix="/api/management", tags=["hello"])
api_router.include_router(users.router, prefix="/api/management/users", tags=["users"])
api_router.include_router(workspaces.router, prefix="/api/management/workspaces", tags=["workspaces"])
api_router.include_router(agents.router, prefix="/api/management/agents", tags=["agents"])
api_router.include_router(permissions.router, prefix="/api/management", tags=["permissions"])
api_router.include_router(public.router, prefix="/api/management/public", tags=["public"])

