from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from packages.common.models.base import BaseModel


class ChatThread(BaseModel):
    """聊天会话模型"""

    __tablename__ = "chat_threads"
    __table_args__ = (
        Index(
            "ix_chat_threads_agent_user_thread_mode",
            "agent_id",
            "user_id",
            "thread_id",
            "mode",
            unique=True,
        ),
    )

    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    # internal user id
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    # CloudBase uid（仅用于调试/追踪，不作为关联键）
    cloudbase_uid = Column(String(255), nullable=True, index=True)
    thread_id = Column(String(255), nullable=False, index=True)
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
