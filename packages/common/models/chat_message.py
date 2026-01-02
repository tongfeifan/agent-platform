from sqlalchemy import Column, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class ChatMessage(BaseModel):
    """聊天消息模型 - 用于存储用户视角的聊天记录"""

    __tablename__ = "chat_messages"

    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    # internal user id
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    # CloudBase uid（仅用于调试/追踪，不作为关联键）
    cloudbase_uid = Column(String(255), nullable=True, index=True)
    thread_id = Column(String(255), nullable=False)  # 会话 ID（客户端生成）
    role = Column(String(50), nullable=False)  # "user" 或 "assistant"
    content = Column(JSON, nullable=False)  # {"text": "...", "execution_steps": [...]}
    mode = Column(String(20), nullable=False, default="debug")  # "debug" 或 "published" - 运行模式
    thread_id_fk = Column(Integer, ForeignKey("chat_threads.id"), nullable=True)

    # 关系
    agent = relationship("Agent")
    thread = relationship("ChatThread", back_populates="messages")

    # 索引
    __table_args__ = (
        Index("ix_chat_messages_agent_thread", "agent_id", "thread_id"),
        Index("ix_chat_messages_agent_thread_mode", "agent_id", "thread_id", "mode"),
        Index("ix_chat_messages_agent_user_thread", "agent_id", "user_id", "thread_id"),
        Index(
            "ix_chat_messages_agent_user_thread_mode",
            "agent_id",
            "user_id",
            "thread_id",
            "mode",
        ),
    )
