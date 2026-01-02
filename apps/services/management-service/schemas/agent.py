from datetime import datetime
from typing import Optional

from packages.common.models.agent import AgentStatus
from packages.common.schemas.agent_config import AgentConfig
from packages.common.schemas.base import BaseSchema
from schemas.user import UserBriefResponse


class AgentBase(BaseSchema):
    """智能体基础 Schema"""

    name: str
    description: Optional[str] = None
    workspace_id: int


class AgentCreate(BaseSchema):
    """创建智能体请求 Schema"""

    name: str
    description: Optional[str] = None
    workspace_id: int
    config: Optional[AgentConfig] = None
    author_ids: Optional[list[int]] = None


class AgentUpdate(BaseSchema):
    """更新智能体请求 Schema"""

    name: Optional[str] = None
    description: Optional[str] = None
    config: Optional[AgentConfig] = None
    author_ids: Optional[list[int]] = None


class AgentPublish(BaseSchema):
    """发布智能体请求 Schema
    
    如果 version 为空，则自动生成下一个正式版本号（Y+1，Z=0）
    """

    version: Optional[str] = None


class AgentConfigUpdate(BaseSchema):
    """更新智能体配置请求 Schema"""

    config: AgentConfig


class AgentResponse(AgentBase):
    """智能体响应 Schema"""

    id: int
    status: AgentStatus
    version: Optional[str] = None
    published_at: Optional[datetime] = None
    config: Optional[AgentConfig] = None
    authors: list[UserBriefResponse] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
