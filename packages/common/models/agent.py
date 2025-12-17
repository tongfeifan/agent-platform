import enum
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class AgentStatus(enum.Enum):
    """智能体状态枚举"""

    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Agent(BaseModel):
    """智能体模型"""

    __tablename__ = "agents"

    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False, index=True)

    # 新增字段
    status = Column(
        SQLEnum(AgentStatus),
        default=AgentStatus.DRAFT,
        nullable=False,
        index=True,
    )
    version = Column(String(50), nullable=True)
    published_at = Column(DateTime, nullable=True)

    # 配置字段 - 使用 JSON 存储完整配置
    config = Column(JSON, nullable=True)

    # 关系
    workspace = relationship("Workspace", back_populates="agents")

