from sqlalchemy import Column, ForeignKey, Integer, String, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from packages.common.models.base import BaseModel


class ChatThread(BaseModel):
    """聊天会话模型"""

    __tablename__ = "chat_threads"

    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    thread_id = Column(String(255), nullable=False, unique=True, index=True)
    title = Column(String(255), nullable=True)  # 可选的标题（默认用第一条消息）
    mode = Column(String(20), nullable=False, default="published")
    last_message_at = Column(
        DateTime, 
        default=lambda: datetime.now(timezone.utc), 
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=True
    )  # 最后一条消息时间
    message_count = Column(Integer, default=0)  # 消息数量

    # 关系
    agent = relationship("Agent")
    messages = relationship("ChatMessage", back_populates="thread", cascade="all, delete-orphan")

