from datetime import datetime
from typing import Any, Dict, Literal, Optional

from packages.common.models.agent import AgentStatus
from packages.common.schemas.base import BaseSchema


class ChatRequest(BaseSchema):
    """聊天请求 Schema（适配 antdesign/x）"""

    query: Optional[str] = None  # 兼容 query 字段
    message: Optional[str] = None  # 兼容 message 字段
    thread_id: str  # 必需，用于标识会话
    mode: Literal["debug", "published"] = "published"  # 运行模式：debug=使用编辑态配置，published=使用发布态配置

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


class ThreadInfo(BaseSchema):
    """会话信息 Schema"""

    thread_id: str
    title: Optional[str] = None
    last_message_at: Optional[datetime] = None
    message_count: int = 0
    created_at: datetime


class ThreadListResponse(BaseSchema):
    """会话列表响应 Schema"""

    threads: list[ThreadInfo]


class PublishedAgentAuthor(BaseSchema):
    """已发布智能体作者信息"""

    id: int
    username: str
    nick_name: str


class PublishedAgentResponse(BaseSchema):
    """已发布智能体响应 Schema"""

    id: int
    name: str
    description: Optional[str] = None
    version: Optional[str] = None
    published_at: Optional[datetime] = None
    authors: list[PublishedAgentAuthor] = []
    created_at: datetime
    updated_at: datetime


class PublishedAgentDetailResponse(PublishedAgentResponse):
    """已发布智能体详情（给对话页用，避免暴露编辑态/敏感配置）"""

    status: AgentStatus


class ChatRunCreateResponse(BaseSchema):
    """创建聊天运行响应"""

    run_id: int
