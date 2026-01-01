from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from packages.common.models.chat_thread import ChatThread
from packages.common.models.chat_message import ChatMessage
from packages.common.repositories.base import BaseRepository


class ChatThreadRepository(BaseRepository[ChatThread]):
    """聊天会话 Repository"""

    def __init__(self, db: Session):
        super().__init__(ChatThread, db)

    def get_by_agent(
        self,
        agent_id: int,
        user_id: str,
        mode: str = "published",
        skip: int = 0,
        limit: int = 100,
    ) -> List[ChatThread]:
        """获取指定智能体的所有会话列表
        
        Args:
            agent_id: Agent ID
            user_id: 用户 ID（CloudBase uid）
            mode: 运行模式 ("debug" 或 "published")
            skip: 跳过数量
            limit: 限制数量
        """
        return (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.user_id == user_id,
                self.model.mode == mode,
            )
            .order_by(self.model.last_message_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_thread_id(
        self, agent_id: int, user_id: str, thread_id: str, mode: str = "published"
    ) -> Optional[ChatThread]:
        """根据 thread_id 获取会话记录"""
        return (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.user_id == user_id,
                self.model.thread_id == thread_id,
                self.model.mode == mode,
            )
            .first()
        )

    def claim_unowned_thread(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        mode: str = "published",
    ) -> int:
        """将 user_id 为空的 thread 归属到指定用户（用于兼容历史数据）"""
        q = (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.thread_id == thread_id,
                self.model.mode == mode,
                self.model.user_id.is_(None),
            )
        )
        updated = q.update({self.model.user_id: user_id}, synchronize_session=False)
        if updated:
            self.db.commit()
        return int(updated or 0)

    def create_or_update(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        mode: str = "published",
        title: Optional[str] = None,
    ) -> ChatThread:
        """创建或更新会话记录
        
        如果记录不存在则创建，如果存在且提供了 title 则更新。
        """
        thread = self.get_by_thread_id(agent_id, user_id, thread_id, mode)
        
        now = datetime.now(timezone.utc)
        if not thread:
            thread = self.create(
                agent_id=agent_id,
                user_id=user_id,
                thread_id=thread_id,
                mode=mode,
                title=title or "新对话",
                last_message_at=now,
                message_count=0
            )
        elif title:
            thread.title = title
            self.db.commit()
            self.db.refresh(thread)
            
        return thread

    def update_last_message(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        mode: str = "published",
    ) -> Optional[ChatThread]:
        """更新最后消息时间和计数"""
        thread = self.get_by_thread_id(agent_id, user_id, thread_id, mode)
        if thread:
            now = datetime.now(timezone.utc)
            thread.last_message_at = now
            thread.message_count += 1
            self.db.commit()
            self.db.refresh(thread)
        return thread

    def delete_thread(
        self, agent_id: int, user_id: str, thread_id: str, mode: str = "published"
    ) -> bool:
        """删除会话及其关联的消息"""
        thread = (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.user_id == user_id,
                self.model.thread_id == thread_id,
                self.model.mode == mode,
            )
            .first()
        )
        if thread:
            # 级联删除消息（已经在模型定义中设置了 cascade）
            self.db.delete(thread)
            self.db.commit()
            return True
        return False
