import enum

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Enum as SQLEnum, ForeignKey, Integer, JSON, String, Table, Text
from sqlalchemy.orm import foreign, relationship

from packages.common.models.base import Base, BaseModel
from packages.common.models.agent_version import AgentVersion


class AgentStatus(enum.Enum):
    """智能体状态枚举"""

    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


agent_authors = Table(
    "agent_authors",
    Base.metadata,
    Column("agent_id", Integer, ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("created_at", DateTime, default=lambda: datetime.now(timezone.utc), nullable=False),
    Column(
        "updated_at",
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    ),
)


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

    # 个人主页字段
    is_featured = Column(Boolean, default=False, nullable=False, server_default="0")
    tags = Column(JSON, nullable=True)
    example_questions = Column(JSON, nullable=True)
    example_dialogue = Column(Text, nullable=True)
    use_count = Column(Integer, default=0, nullable=False, server_default="0")

    # 关系
    workspace = relationship("Workspace", back_populates="agents")
    versions = relationship("AgentVersion", back_populates="agent", foreign_keys="AgentVersion.agent_id")
    published_version = relationship(
        "AgentVersion",
        primaryjoin=lambda: Agent.published_version_id == foreign(AgentVersion.id),  # type: ignore[name-defined]
        uselist=False,
        viewonly=True,
    )
    authors = relationship(
        "User",
        secondary=agent_authors,
        back_populates="authored_agents",
        lazy="selectin",
    )
