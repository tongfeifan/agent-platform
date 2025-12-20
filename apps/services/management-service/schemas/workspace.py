from datetime import datetime
from typing import Optional

from packages.common.schemas.base import BaseSchema


class WorkspaceBase(BaseSchema):
    """工作空间基础 Schema"""

    name: str
    description: Optional[str] = None
    is_personal: bool = False


class WorkspaceCreate(BaseSchema):
    """创建工作空间请求 Schema"""

    name: str
    description: Optional[str] = None
    is_personal: bool = False


class WorkspaceUpdate(BaseSchema):
    """更新工作空间请求 Schema"""

    name: Optional[str] = None
    description: Optional[str] = None


class WorkspaceResponse(WorkspaceBase):
    """工作空间响应 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime
    is_personal: bool

    model_config = {"from_attributes": True}

