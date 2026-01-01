from typing import Any, List

from sqlalchemy.orm import Session

from packages.common.models.chat_message import ChatMessage
from packages.common.repositories.base import BaseRepository
from packages.common.repositories.chat_thread_repository import ChatThreadRepository


class ChatMessageRepository(BaseRepository[ChatMessage]):
    """聊天消息 Repository"""

    def __init__(self, db: Session):
        super().__init__(ChatMessage, db)
        self.thread_repo = ChatThreadRepository(db)

    def get_by_thread_id(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        mode: str = "debug",
        skip: int = 0,
        limit: int = 1000,
    ) -> List[ChatMessage]:
        """获取指定会话的聊天记录，按创建时间排序
        
        Args:
            agent_id: Agent ID
            user_id: 用户 ID（CloudBase uid）
            thread_id: 会话 ID
            mode: 运行模式 ("debug" 或 "published")
            skip: 跳过数量
            limit: 限制数量
        """
        return (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.user_id == user_id,
                self.model.thread_id == thread_id,
                self.model.mode == mode,
            )
            .order_by(self.model.created_at.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def claim_unowned_messages(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        mode: str = "debug",
    ) -> int:
        """将 user_id 为空的历史消息归属到指定用户（用于兼容历史数据）"""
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

    def create_user_message(
        self, agent_id: int, user_id: str, thread_id: str, text: str, mode: str = "debug"
    ) -> ChatMessage:
        """创建用户消息
        
        Args:
            agent_id: Agent ID
            user_id: 用户 ID（CloudBase uid）
            thread_id: 会话 ID
            text: 消息文本
            mode: 运行模式 ("debug" 或 "published")
        """
        # 兼容历史数据：如果该 thread 存在 user_id 为空的记录，先归属到当前用户，确保刷新后能加载到历史记录
        self.thread_repo.claim_unowned_thread(agent_id, user_id, thread_id, mode)
        self.claim_unowned_messages(agent_id, user_id, thread_id, mode)

        # 1. 确保 thread 存在
        thread = self.thread_repo.get_by_thread_id(agent_id, user_id, thread_id, mode)
        if not thread:
            # 第一条消息，使用前50字符作为标题
            title = text[:50] if text else "新对话"
            thread = self.thread_repo.create_or_update(agent_id, user_id, thread_id, mode, title=title)
        else:
            # 更新最后消息时间
            self.thread_repo.update_last_message(agent_id, user_id, thread_id, mode)

        # 2. 创建消息
        content = {"text": text}
        return self.create(
            agent_id=agent_id,
            user_id=user_id,
            thread_id=thread_id,
            role="user",
            content=content,
            mode=mode,
            thread_id_fk=thread.id,
        )

    def create_assistant_message(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        content: dict[str, Any],
        mode: str = "debug",
    ) -> ChatMessage:
        """创建 AI 回复消息
        
        Args:
            agent_id: Agent ID
            user_id: 用户 ID（CloudBase uid）
            thread_id: 会话 ID
            content: 消息内容
            mode: 运行模式 ("debug" 或 "published")
        """
        # 1. 更新 thread 最后消息时间
        thread = self.thread_repo.get_by_thread_id(agent_id, user_id, thread_id, mode)
        thread_id_fk = None
        if thread:
            self.thread_repo.update_last_message(agent_id, user_id, thread_id, mode)
            thread_id_fk = thread.id

        # 2. 创建消息
        return self.create(
            agent_id=agent_id,
            user_id=user_id,
            thread_id=thread_id,
            role="assistant",
            content=content,
            mode=mode,
            thread_id_fk=thread_id_fk,
        )

    def delete_by_thread_id(self, agent_id: int, thread_id: str) -> int:
        """删除指定会话的所有消息，返回删除的数量"""
        count = (
            self.db.query(self.model)
            .filter(
                self.model.agent_id == agent_id,
                self.model.thread_id == thread_id,
            )
            .delete()
        )
        self.db.commit()
        return count
