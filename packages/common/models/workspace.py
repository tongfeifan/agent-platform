from sqlalchemy import Column, String, Text
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class Workspace(BaseModel):
    """工作空间模型"""

    __tablename__ = "workspaces"

    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)

    # 关系
    agents = relationship("Agent", back_populates="workspace", cascade="all, delete-orphan")
    members = relationship("WorkspaceMember", back_populates="workspace", cascade="all, delete-orphan")

