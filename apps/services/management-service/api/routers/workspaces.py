from typing import List

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from api.dependencies import get_current_user_id, get_db
from api.permissions import (
    require_workspace_delete,
    require_workspace_read,
    require_workspace_write,
)
from packages.common.models.workspace_member import WorkspaceRole
from schemas.workspace import WorkspaceCreate, WorkspaceResponse, WorkspaceUpdate
from services.workspace_service import WorkspaceService

router = APIRouter()


@router.post("/", response_model=WorkspaceResponse, status_code=201)
async def create_workspace(
    workspace_data: WorkspaceCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> WorkspaceResponse:
    """创建工作空间（创建者自动成为OWNER）"""
    # 从中间件注入的用户信息中获取当前用户ID
    current_user_id = get_current_user_id(request)
    service = WorkspaceService(db)
    workspace = service.create_workspace(workspace_data, current_user_id)
    return WorkspaceResponse.model_validate(workspace)


@router.get("/", response_model=List[WorkspaceResponse])
async def get_workspaces(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[WorkspaceResponse]:
    """获取工作空间列表（只能看到自己有权限的工作空间）"""
    # 使用当前登录用户的ID
    current_user_id = get_current_user_id(request)
    service = WorkspaceService(db)
    workspaces = service.get_workspaces(user_id=current_user_id, skip=skip, limit=limit)
    return [WorkspaceResponse.model_validate(ws) for ws in workspaces]


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _role: WorkspaceRole = Depends(require_workspace_read),
) -> WorkspaceResponse:
    """获取工作空间（需要VIEWER权限）"""
    service = WorkspaceService(db)
    workspace = service.get_workspace(workspace_id)
    return WorkspaceResponse.model_validate(workspace)


@router.put("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: int,
    workspace_data: WorkspaceUpdate,
    request: Request,
    db: Session = Depends(get_db),
    _role: WorkspaceRole = Depends(require_workspace_write),
) -> WorkspaceResponse:
    """更新工作空间（需要DEVELOPER权限）"""
    service = WorkspaceService(db)
    workspace = service.update_workspace(workspace_id, workspace_data)
    return WorkspaceResponse.model_validate(workspace)


@router.delete("/{workspace_id}", status_code=204)
async def delete_workspace(
    workspace_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _role: WorkspaceRole = Depends(require_workspace_delete),
) -> None:
    """删除工作空间（需要OWNER权限）"""
    service = WorkspaceService(db)
    service.delete_workspace(workspace_id)

