from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.workspace import Workspace
from packages.common.models.workspace_member import WorkspaceMember, WorkspaceRole
from packages.common.repositories.workspace_member_repository import WorkspaceMemberRepository
from packages.common.repositories.workspace_repository import WorkspaceRepository


class PermissionService:
    """权限服务"""

    def __init__(self, db: Session):
        self.db = db
        self.workspace_repo = WorkspaceRepository(db)
        self.member_repo = WorkspaceMemberRepository(db)

    def get_user_role(self, workspace_id: int, user_id: int) -> Optional[WorkspaceRole]:
        """获取用户在工作空间中的角色"""
        # 检查是否是成员
        member = self.member_repo.get_by_workspace_and_user(workspace_id, user_id)
        if member:
            return member.role

        return None

    def check_permission(
        self,
        workspace_id: int,
        user_id: int,
        required_role: WorkspaceRole,
        allow_higher: bool = True,
    ) -> WorkspaceRole:
        """检查用户是否有指定权限，返回用户的实际角色"""
        user_role = self.get_user_role(workspace_id, user_id)
        if user_role is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this workspace",
            )

        # 角色权限等级：OWNER > DEVELOPER > VIEWER
        role_hierarchy = {
            WorkspaceRole.OWNER: 3,
            WorkspaceRole.DEVELOPER: 2,
            WorkspaceRole.VIEWER: 1,
        }

        user_level = role_hierarchy.get(user_role, 0)
        required_level = role_hierarchy.get(required_role, 0)

        if allow_higher:
            if user_level < required_level:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Required role: {required_role.value}, your role: {user_role.value}",
                )
        else:
            if user_role != required_role:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Required role: {required_role.value}, your role: {user_role.value}",
                )

        return user_role

    def grant_permission(
        self, workspace_id: int, user_id: int, role: WorkspaceRole, granted_by: int
    ) -> WorkspaceMember:
        """授予用户权限（只有OWNER可以）"""
        # 检查工作空间是否存在且是否为个人工作空间
        workspace = self.workspace_repo.get(workspace_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found",
            )
        if workspace.is_personal:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot add members to personal workspace",
            )

        # 检查授予者是否有权限
        self.check_permission(workspace_id, granted_by, WorkspaceRole.OWNER)

        # 检查用户是否已经是成员
        existing = self.member_repo.get_by_workspace_and_user(workspace_id, user_id)
        if existing:
            # 更新角色
            existing.role = role
            self.db.commit()
            self.db.refresh(existing)
            return existing

        # 创建新成员关系
        member = self.member_repo.create(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )
        return member

    def revoke_permission(
        self, workspace_id: int, user_id: int, revoked_by: int
    ) -> bool:
        """收回用户权限（只有OWNER可以）"""
        # 检查工作空间是否存在且是否为个人工作空间
        workspace = self.workspace_repo.get(workspace_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found",
            )
        if workspace.is_personal:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot revoke members from personal workspace",
            )

        # 检查收回者是否有权限
        self.check_permission(workspace_id, revoked_by, WorkspaceRole.OWNER)

        # 不能收回自己的权限（如果是OWNER）
        user_role = self.get_user_role(workspace_id, user_id)
        if user_role == WorkspaceRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot revoke permission from workspace owner",
            )

        # 删除成员关系
        member = self.member_repo.get_by_workspace_and_user(workspace_id, user_id)
        if member:
            return self.member_repo.delete(member.id)
        return False

    def get_workspace_members(self, workspace_id: int, user_id: int) -> list[WorkspaceMember]:
        """获取工作空间的所有成员（需要VIEWER权限）"""
        self.check_permission(workspace_id, user_id, WorkspaceRole.VIEWER)
        return self.member_repo.get_by_workspace_id(workspace_id)

