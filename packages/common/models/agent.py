import enum

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import foreign, relationship

from packages.common.models.base import BaseModel
from packages.common.models.agent_version import AgentVersion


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
    # 不使用数据库外键兜底（避免循环外键/迁移复杂度），由应用层保证一致性
    published_version_id = Column(Integer, nullable=True, index=True)

    # 配置字段 - 使用 JSON 存储完整配置（编辑态）
    config = Column(JSON, nullable=True)

    # 关系
    workspace = relationship("Workspace", back_populates="agents")
    versions = relationship("AgentVersion", back_populates="agent", foreign_keys="AgentVersion.agent_id")
    published_version = relationship(
        "AgentVersion",
        primaryjoin=lambda: Agent.published_version_id == foreign(AgentVersion.id),  # type: ignore[name-defined]
        uselist=False,
        viewonly=True,
    )

