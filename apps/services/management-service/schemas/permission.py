from datetime import datetime
from typing import Optional

from packages.common.models.workspace_member import WorkspaceRole
from packages.common.schemas.base import BaseSchema


class WorkspaceMemberResponse(BaseSchema):
    """工作空间成员响应 Schema"""

    id: int
    workspace_id: int
    user_id: int
    role: WorkspaceRole
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceMemberCreate(BaseSchema):
    """授予权限请求 Schema"""

    user_id: int
    role: WorkspaceRole


class WorkspaceMemberUpdate(BaseSchema):
    """更新权限请求 Schema"""

    role: WorkspaceRole


class WorkspaceMemberDetailResponse(BaseSchema):
    """工作空间成员详情响应 Schema（包含用户信息）"""

    id: int
    workspace_id: int
    user_id: int
    role: WorkspaceRole
    username: str
    email: Optional[str] = None
    nick_name: str
    created_at: datetime
    updated_at: datetime

