from sqlalchemy import Column, ForeignKey, Index, Integer, JSON
from sqlalchemy.orm import relationship

from packages.common.models.base import BaseModel


class ChatRunEvent(BaseModel):
    """聊天运行事件（流式输出持久化）"""

    __tablename__ = "chat_run_events"

    run_id = Column(Integer, ForeignKey("chat_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    payload = Column(JSON, nullable=False)

    run = relationship("ChatRun", back_populates="events")

    __table_args__ = (Index("ix_chat_run_events_run_id_id", "run_id", "id"),)

