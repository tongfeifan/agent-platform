from typing import List

from sqlalchemy.orm import Session

from packages.common.models.workspace import Workspace
from packages.common.models.workspace_member import WorkspaceMember
from packages.common.repositories.base import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    """工作空间 Repository"""

    def __init__(self, db: Session):
        super().__init__(Workspace, db)

    def get_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> List[Workspace]:
        """根据用户 ID 获取该用户有权限的工作空间列表（通过 WorkspaceMember）"""
        return (
            self.db.query(self.model)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == self.model.id)
            .filter(WorkspaceMember.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .all()
        )

