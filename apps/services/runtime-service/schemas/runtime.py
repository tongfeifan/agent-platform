from typing import Any, Dict, Optional

from packages.common.schemas.base import BaseSchema


class ChatRequest(BaseSchema):
    """聊天请求 Schema（适配 antdesign/x）"""

    query: Optional[str] = None  # 兼容 query 字段
    message: Optional[str] = None  # 兼容 message 字段
    thread_id: str  # 必需，用于标识会话

    def get_message(self) -> str:
        """获取消息内容（优先使用 message，其次 query）"""
        return self.message or self.query or ""


class ChatChunk(BaseSchema):
    """聊天流式响应块 Schema"""

    id: int
    data: str


class ChatMessage(BaseSchema):
    """聊天消息 Schema"""

    role: str  # "user" 或 "assistant"
    content: Dict[str, Any]  # 消息内容，通常包含 "text" 字段


class ChatHistoryResponse(BaseSchema):
    """聊天历史响应 Schema"""

    messages: list[ChatMessage]

