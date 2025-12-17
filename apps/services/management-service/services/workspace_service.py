from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.workspace_member import WorkspaceRole
from packages.common.models.workspace import Workspace
from packages.common.repositories.user_repository import UserRepository
from packages.common.repositories.workspace_member_repository import WorkspaceMemberRepository
from packages.common.repositories.workspace_repository import WorkspaceRepository
from schemas.workspace import WorkspaceCreate, WorkspaceUpdate
from services.base import BaseService
from services.user_service import UserService


class WorkspaceService(BaseService[WorkspaceRepository]):
    """工作空间服务"""

    def __init__(self, db: Session):
        repository = WorkspaceRepository(db)
        super().__init__(repository)
        self.db = db

    def create_workspace(self, workspace_data: WorkspaceCreate, creator_id: int) -> Workspace:
        """创建工作空间，并自动将创建者添加为OWNER成员"""
        # 验证用户是否存在
        user_repo = UserRepository(self.db)
        user = user_repo.get(creator_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # 创建工作空间
        workspace = self.repository.create(**workspace_data.model_dump())

        # 自动将创建者添加为OWNER成员
        member_repo = WorkspaceMemberRepository(self.db)
        member_repo.create(
            workspace_id=workspace.id,
            user_id=creator_id,
            role=WorkspaceRole.OWNER,
        )

        return workspace

    def get_workspace(self, workspace_id: int) -> Workspace:
        """获取工作空间"""
        workspace = self.repository.get(workspace_id)
        if not workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found",
            )
        return workspace

    def get_workspaces(
        self, user_id: Optional[int] = None, skip: int = 0, limit: int = 100
    ) -> List[Workspace]:
        """获取工作空间列表（如果指定user_id，返回该用户有权限的工作空间）"""
        if user_id:
            return self.repository.get_by_user_id(user_id, skip=skip, limit=limit)
        return self.repository.get_all(skip=skip, limit=limit)

    def update_workspace(
        self, workspace_id: int, workspace_data: WorkspaceUpdate
    ) -> Workspace:
        """更新工作空间"""
        self.get_workspace(workspace_id)
        update_data = workspace_data.model_dump(exclude_unset=True)
        updated_workspace = self.repository.update(workspace_id, **update_data)
        if not updated_workspace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workspace not found",
            )
        return updated_workspace

    def delete_workspace(self, workspace_id: int) -> bool:
        """删除工作空间"""
        self.get_workspace(workspace_id)
        return self.repository.delete(workspace_id)

