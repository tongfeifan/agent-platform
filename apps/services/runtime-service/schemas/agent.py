from datetime import datetime
from typing import Optional

from packages.common.models.agent import AgentStatus
from packages.common.schemas.base import BaseSchema


class AgentResponse(BaseSchema):
    """智能体响应 Schema（运行服务）"""

    id: int
    name: str
    description: Optional[str] = None
    workspace_id: int
    status: AgentStatus
    version: Optional[str] = None
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

