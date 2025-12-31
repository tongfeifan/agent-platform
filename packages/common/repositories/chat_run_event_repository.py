from typing import Any, List, Optional

from sqlalchemy.orm import Session

from packages.common.models.chat_run_event import ChatRunEvent
from packages.common.repositories.base import BaseRepository


class ChatRunEventRepository(BaseRepository[ChatRunEvent]):
    """ChatRunEvent Repository"""

    def __init__(self, db: Session):
        super().__init__(ChatRunEvent, db)

    def append_event(self, run_id: int, payload: dict[str, Any]) -> ChatRunEvent:
        return self.create(run_id=run_id, payload=payload)

    def list_events_after_id(
        self,
        run_id: int,
        after_id: int,
        limit: int = 500,
    ) -> List[ChatRunEvent]:
        q = self.db.query(self.model).filter(self.model.run_id == run_id)
        if after_id > 0:
            q = q.filter(self.model.id > after_id)
        return q.order_by(self.model.id.asc()).limit(limit).all()

    def get_last_event_id(self, run_id: int) -> Optional[int]:
        last = (
            self.db.query(self.model.id)
            .filter(self.model.run_id == run_id)
            .order_by(self.model.id.desc())
            .first()
        )
        return int(last[0]) if last else None

