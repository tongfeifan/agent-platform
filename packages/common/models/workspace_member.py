import enum
from sqlalchemy import Column, Enum as SQLEnum, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class WorkspaceRole(enum.Enum):
    """工作空间角色枚举"""

    OWNER = "owner"
    DEVELOPER = "developer"
    VIEWER = "viewer"


class WorkspaceMember(BaseModel):
    """工作空间成员模型（权限关联表）"""

    __tablename__ = "workspace_members"

    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(
        SQLEnum(WorkspaceRole),
        default=WorkspaceRole.VIEWER,
        nullable=False,
        index=True,
    )

    # 唯一约束：一个用户在一个工作空间中只能有一个角色
    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),)

    # 关系
    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User", back_populates="workspace_memberships")

