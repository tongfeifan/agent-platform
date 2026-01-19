from sqlalchemy import Column, String, Text, JSON
from sqlalchemy.orm import relationship

from packages.common.models.agent import agent_authors
from packages.common.models.base import BaseModel


class User(BaseModel):
    """用户模型"""

    __tablename__ = "users"

    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=True)
    phone_number = Column(String(64), unique=True, index=True, nullable=True)
    nick_name = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=True)
    cloudbase_uid = Column(String(255), unique=True, index=True, nullable=True)

    # 个人主页字段
    avatar_url = Column(String(1024), nullable=True)
    positioning = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    expertise_tags = Column(JSON, nullable=True)
    external_links = Column(JSON, nullable=True)

    # 关系
    workspace_memberships = relationship("WorkspaceMember", back_populates="user", cascade="all, delete-orphan")
    authored_agents = relationship(
        "Agent",
        secondary=agent_authors,
        back_populates="authors",
        lazy="selectin",
    )
