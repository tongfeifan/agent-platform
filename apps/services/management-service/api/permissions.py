from typing import Optional

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from api.dependencies import get_current_user_id, get_db
from packages.common.models.agent import Agent
from packages.common.models.workspace import Workspace
from packages.common.models.workspace_member import WorkspaceRole
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.repositories.workspace_repository import WorkspaceRepository
from services.permission_service import PermissionService


def get_permission_service(db: Session = Depends(get_db)) -> PermissionService:
    """获取权限服务"""
    return PermissionService(db)


def require_workspace_permission(
    workspace_id: int,
    required_role: WorkspaceRole,
    request: Request,
    permission_service: PermissionService = Depends(get_permission_service),
) -> WorkspaceRole:
    """要求工作空间权限的依赖注入"""
    user_id = get_current_user_id(request)
    return permission_service.check_permission(workspace_id, user_id, required_role)


def require_workspace_read(
    workspace_id: int,
    request: Request,
    permission_service: PermissionService = Depends(get_permission_service),
) -> WorkspaceRole:
    """要求工作空间读权限（VIEWER及以上）"""
    user_id = get_current_user_id(request)
    return permission_service.check_permission(workspace_id, user_id, WorkspaceRole.VIEWER)


def require_workspace_write(
    workspace_id: int,
    request: Request,
    permission_service: PermissionService = Depends(get_permission_service),
) -> WorkspaceRole:
    """要求工作空间写权限（DEVELOPER及以上）"""
    user_id = get_current_user_id(request)
    return permission_service.check_permission(workspace_id, user_id, WorkspaceRole.DEVELOPER)


def require_workspace_delete(
    workspace_id: int,
    request: Request,
    permission_service: PermissionService = Depends(get_permission_service),
) -> WorkspaceRole:
    """要求工作空间删除权限（OWNER）"""
    user_id = get_current_user_id(request)
    return permission_service.check_permission(workspace_id, user_id, WorkspaceRole.OWNER)


def get_workspace_from_agent(
    agent_id: int,
    db: Session = Depends(get_db),
) -> Workspace:
    """从Agent ID获取工作空间"""
    agent_repo = AgentRepository(db)
    agent = agent_repo.get(agent_id)
    if not agent:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )

    workspace_repo = WorkspaceRepository(db)
    workspace = workspace_repo.get(agent.workspace_id)
    if not workspace:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    return workspace


def require_agent_read(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> tuple[Agent, WorkspaceRole]:
    """要求Agent读权限（通过workspace继承）"""
    workspace = get_workspace_from_agent(agent_id, db)
    role = require_workspace_read(workspace.id, request, permission_service)
    agent_repo = AgentRepository(db)
    agent = agent_repo.get(agent_id)
    if not agent:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    return agent, role


def require_agent_write(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> tuple[Agent, WorkspaceRole]:
    """要求Agent写权限（通过workspace继承）"""
    workspace = get_workspace_from_agent(agent_id, db)
    role = require_workspace_write(workspace.id, request, permission_service)
    agent_repo = AgentRepository(db)
    agent = agent_repo.get(agent_id)
    if not agent:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    return agent, role


def require_agent_delete(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    permission_service: PermissionService = Depends(get_permission_service),
) -> tuple[Agent, WorkspaceRole]:
    """要求Agent删除权限（通过workspace继承，OWNER）"""
    workspace = get_workspace_from_agent(agent_id, db)
    role = require_workspace_delete(workspace.id, request, permission_service)
    agent_repo = AgentRepository(db)
    agent = agent_repo.get(agent_id)
    if not agent:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    return agent, role

