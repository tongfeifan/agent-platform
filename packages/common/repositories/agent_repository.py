from typing import List

from sqlalchemy.orm import Session

from packages.common.models.agent import Agent, AgentStatus
from packages.common.repositories.base import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    """智能体 Repository"""

    def __init__(self, db: Session):
        super().__init__(Agent, db)

    def get_by_workspace_id(
        self, workspace_id: int, skip: int = 0, limit: int = 100
    ) -> List[Agent]:
        """根据工作空间 ID 获取智能体列表"""
        return (
            self.db.query(self.model)
            .filter(self.model.workspace_id == workspace_id)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_published_agents(
        self, skip: int = 0, limit: int = 100
    ) -> List[Agent]:
        """获取已发布的智能体列表"""
        return (
            self.db.query(self.model)
            .filter(self.model.status == AgentStatus.PUBLISHED)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_published_agent(self, agent_id: int) -> Agent | None:
        """获取已发布的智能体"""
        return (
            self.db.query(self.model)
            .filter(
                self.model.id == agent_id,
                self.model.status == AgentStatus.PUBLISHED,
            )
            .first()
        )

