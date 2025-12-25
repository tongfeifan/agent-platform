from datetime import datetime
from typing import Any, Dict

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class AgentVersion(BaseModel):
    """智能体版本模型 - 存储发布时的配置快照"""

    __tablename__ = "agent_versions"

    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False, index=True)
    version = Column(String(50), nullable=False)
    config = Column(JSON, nullable=False)  # 冻结的完整配置快照
    published_at = Column(DateTime, nullable=False)

    # 关系
    agent = relationship("Agent", back_populates="versions", foreign_keys=[agent_id])

