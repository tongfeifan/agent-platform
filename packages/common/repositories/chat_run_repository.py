from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from packages.common.models.chat_run import ChatRun
from packages.common.repositories.base import BaseRepository


class ChatRunRepository(BaseRepository[ChatRun]):
    """ChatRun Repository"""

    def __init__(self, db: Session):
        super().__init__(ChatRun, db)

    def create_run(
        self,
        agent_id: int,
        user_id: int,
        thread_id: str,
        user_message: str,
        mode: str = "published",
    ) -> ChatRun:
        now = datetime.now(timezone.utc)
        return self.create(
            agent_id=agent_id,
            user_id=user_id,
            thread_id=thread_id,
            user_message=user_message,
            mode=mode,
            status="running",
            started_at=now,
            finished_at=None,
        )

    def mark_completed(self, run_id: int) -> Optional[ChatRun]:
        run = self.get(run_id)
        if not run:
            return None
        now = datetime.now(timezone.utc)
        run.status = "completed"
        run.finished_at = now
        self.db.commit()
        self.db.refresh(run)
        return run

    def mark_error(self, run_id: int, error_message: str) -> Optional[ChatRun]:
        run = self.get(run_id)
        if not run:
            return None
        now = datetime.now(timezone.utc)
        run.status = "error"
        run.error_message = error_message
        run.finished_at = now
        self.db.commit()
        self.db.refresh(run)
        return run
