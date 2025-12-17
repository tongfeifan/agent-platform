from fastapi import APIRouter

from api.routers import agents

api_router = APIRouter()

api_router.include_router(agents.router, prefix="/api", tags=["agents"])

