from typing import Any, Dict, Optional

from packages.common.schemas.base import BaseSchema


class AgentRunRequest(BaseSchema):
    """运行智能体请求 Schema"""

    input_data: Dict[str, Any]


class AgentRunResponse(BaseSchema):
    """运行智能体响应 Schema"""

    agent_id: int
    result: Dict[str, Any]


class ChatRequest(BaseSchema):
    """聊天请求 Schema（适配 antdesign/x）"""

    query: Optional[str] = None  # 兼容 query 字段
    message: Optional[str] = None  # 兼容 message 字段

    def get_message(self) -> str:
        """获取消息内容（优先使用 message，其次 query）"""
        return self.message or self.query or ""


class ChatChunk(BaseSchema):
    """聊天流式响应块 Schema"""

    id: int
    data: str

