from typing import Optional

from sqlalchemy.orm import Session

from packages.common.models.agent_version import AgentVersion
from packages.common.repositories.base import BaseRepository


class AgentVersionRepository(BaseRepository[AgentVersion]):
    """智能体版本 Repository"""

    def __init__(self, db: Session):
        super().__init__(AgentVersion, db)

    def get_by_agent_and_version(
        self, agent_id: int, version: str
    ) -> Optional[AgentVersion]:
        """根据 agent_id 和 version 获取版本记录"""
        return (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.version == version,
            )
            .first()
        )

    def get_latest_by_agent(self, agent_id: int) -> Optional[AgentVersion]:
        """获取指定 agent 的最新版本"""
        return (
            self.db.query(self.model)
            .filter(self.model.agent_id == agent_id)
            .order_by(self.model.published_at.desc())
            .first()
        )

