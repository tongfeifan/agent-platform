from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from api.permissions import (
    get_permission_service,
    require_workspace_delete,
    require_workspace_read,
)
from packages.common.models.user import User
from packages.common.repositories.user_repository import UserRepository
from packages.common.repositories.workspace_member_repository import WorkspaceMemberRepository
from schemas.permission import (
    WorkspaceMemberCreate,
    WorkspaceMemberDetailResponse,
    WorkspaceMemberResponse,
    WorkspaceMemberUpdate,
)
from services.permission_service import PermissionService

router = APIRouter()


@router.post(
    "/workspaces/{workspace_id}/members",
    response_model=WorkspaceMemberResponse,
    status_code=201,
)
async def grant_permission(
    workspace_id: int,
    member_data: WorkspaceMemberCreate,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> WorkspaceMemberResponse:
    """授予用户权限（只有OWNER可以）"""
    current_user_id = request.state.user_id
    member = permission_service.grant_permission(
        workspace_id, member_data.user_id, member_data.role, current_user_id
    )
    return WorkspaceMemberResponse.model_validate(member)


@router.put(
    "/workspaces/{workspace_id}/members/{user_id}",
    response_model=WorkspaceMemberResponse,
)
async def update_permission(
    workspace_id: int,
    user_id: int,
    member_data: WorkspaceMemberUpdate,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> WorkspaceMemberResponse:
    """更新用户权限（只有OWNER可以）"""
    current_user_id = request.state.user_id
    member = permission_service.grant_permission(
        workspace_id, user_id, member_data.role, current_user_id
    )
    return WorkspaceMemberResponse.model_validate(member)


@router.delete(
    "/workspaces/{workspace_id}/members/{user_id}",
    status_code=204,
)
async def revoke_permission(
    workspace_id: int,
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> None:
    """收回用户权限（只有OWNER可以）"""
    current_user_id = request.state.user_id
    permission_service.revoke_permission(workspace_id, user_id, current_user_id)


@router.get(
    "/workspaces/{workspace_id}/members",
    response_model=List[WorkspaceMemberDetailResponse],
)
async def get_workspace_members(
    workspace_id: int,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> List[WorkspaceMemberDetailResponse]:
    """获取工作空间的所有成员（需要VIEWER权限）"""
    # 检查权限
    require_workspace_read(workspace_id, request, permission_service)

    # 获取成员列表
    member_repo = WorkspaceMemberRepository(db)
    members = member_repo.get_by_workspace_id(workspace_id)

    # 获取用户信息
    user_repo = UserRepository(db)
    result = []
    for member in members:
        user = user_repo.get(member.user_id)
        if user:
            result.append(
                WorkspaceMemberDetailResponse(
                    id=member.id,
                    workspace_id=member.workspace_id,
                    user_id=member.user_id,
                    role=member.role,
                    username=user.username,
                    email=user.email,
                    nick_name=user.nick_name,
                    created_at=member.created_at,
                    updated_at=member.updated_at,
                )
            )

    return result

