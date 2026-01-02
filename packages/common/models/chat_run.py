from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class ChatRun(BaseModel):
    """聊天运行（可续传）

    用于在网关强制断开连接（例如 60s）时，把流式输出持久化到 DB，
    让客户端通过 run_id + after_event_id 方式重连续传。
    """

    __tablename__ = "chat_runs"

    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False, index=True)
    # internal user id
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    # CloudBase uid（仅用于调试/追踪，不作为关联键）
    cloudbase_uid = Column(String(255), nullable=True, index=True)
    thread_id = Column(String(255), nullable=False, index=True)
    mode = Column(String(20), nullable=False, default="published", index=True)

    user_message = Column(Text, nullable=False)

    # running | completed | error | canceled
    status = Column(String(20), nullable=False, default="running", index=True)
    error_message = Column(Text, nullable=True)

    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)

    agent = relationship("Agent")
    events = relationship(
        "ChatRunEvent",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="ChatRunEvent.id",
    )
