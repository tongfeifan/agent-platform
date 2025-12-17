from typing import Optional

from sqlalchemy.orm import Session

from packages.common.models.workspace_member import WorkspaceMember, WorkspaceRole
from packages.common.repositories.base import BaseRepository


class WorkspaceMemberRepository(BaseRepository[WorkspaceMember]):
    """工作空间成员 Repository"""

    def __init__(self, db: Session):
        super().__init__(WorkspaceMember, db)

    def get_by_workspace_and_user(
        self, workspace_id: int, user_id: int
    ) -> Optional[WorkspaceMember]:
        """根据工作空间ID和用户ID获取成员记录"""
        return (
            self.db.query(self.model)
            .filter(
                self.model.workspace_id == workspace_id,
                self.model.user_id == user_id,
            )
            .first()
        )

    def get_by_workspace_id(self, workspace_id: int) -> list[WorkspaceMember]:
        """根据工作空间ID获取所有成员"""
        return (
            self.db.query(self.model)
            .filter(self.model.workspace_id == workspace_id)
            .all()
        )

    def get_by_user_id(self, user_id: int) -> list[WorkspaceMember]:
        """根据用户ID获取所有工作空间成员关系"""
        return (
            self.db.query(self.model)
            .filter(self.model.user_id == user_id)
            .all()
        )

