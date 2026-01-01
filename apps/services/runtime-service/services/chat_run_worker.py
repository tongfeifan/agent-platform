import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from packages.common.database.session import SessionLocal
from packages.common.repositories.chat_run_event_repository import ChatRunEventRepository
from packages.common.repositories.chat_run_repository import ChatRunRepository
from services.chat_service import ChatService

logger = logging.getLogger(__name__)


class _CoalescingEventWriter:
    """Coalesce ultra-chatty per-char chunks into fewer DB rows."""
    _FLUSH_THRESHOLD_CHARS = 64

    def __init__(self, db: Session, run_id: int):
        self._db = db
        self._run_id = run_id
        self._event_repo = ChatRunEventRepository(db)

        self._pending_text: str = ""
        self._pending_thought: str = ""
        self._pending_ai_message_id: Optional[str] = None
        self._pending_last_chunk_id: Optional[int] = None

    def _flush_pending(self) -> None:
        if not self._pending_text and not self._pending_thought:
            return

        payload: dict[str, Any] = {}
        if self._pending_last_chunk_id is not None:
            payload["id"] = self._pending_last_chunk_id
        if self._pending_ai_message_id:
            payload["ai_message_id"] = self._pending_ai_message_id
        if self._pending_text:
            payload["text"] = self._pending_text
        if self._pending_thought:
            payload["thought_chain"] = self._pending_thought

        self._event_repo.append_event(self._run_id, payload)
        self._pending_text = ""
        self._pending_thought = ""
        self._pending_ai_message_id = None
        self._pending_last_chunk_id = None

    def add_chunk(self, chunk: dict[str, Any]) -> None:
        # Non-text events should be flushed and written as-is.
        if (
            chunk.get("message_boundary")
            or chunk.get("tool_calls")
            or chunk.get("execution_steps")
            or chunk.get("error")
            or chunk.get("done")
        ):
            self._flush_pending()
            self._event_repo.append_event(self._run_id, chunk)
            return

        text = chunk.get("text")
        thought = chunk.get("thought_chain")
        ai_message_id = chunk.get("ai_message_id")
        chunk_id = chunk.get("id")

        if not isinstance(chunk_id, int):
            chunk_id = None

        # If ai_message_id changes, flush to preserve boundary semantics.
        if self._pending_ai_message_id and ai_message_id and ai_message_id != self._pending_ai_message_id:
            self._flush_pending()

        if isinstance(text, str) and text:
            self._pending_text += text
        if isinstance(thought, str) and thought:
            self._pending_thought += thought
        if ai_message_id:
            self._pending_ai_message_id = str(ai_message_id)
        if chunk_id is not None:
            self._pending_last_chunk_id = int(chunk_id)

        # Flush when buffers become too large.
        if len(self._pending_text) + len(self._pending_thought) >= self._FLUSH_THRESHOLD_CHARS:
            self._flush_pending()

    def finish(self, final_payload: dict[str, Any]) -> None:
        self._flush_pending()
        self._event_repo.append_event(self._run_id, final_payload)


async def start_chat_run(run_id: int) -> None:
    """Start a chat run in background and persist its streamed events."""
    # Let the request finish first.
    await asyncio.sleep(0)
    db = SessionLocal()
    try:
        run_repo = ChatRunRepository(db)
        run = run_repo.get(run_id)
        if not run:
            logger.warning("ChatRun not found: run_id=%s", run_id)
            return

        # Mark started_at if missing (older rows or retries)
        if not run.started_at:
            run.started_at = datetime.now(timezone.utc)
            db.commit()

        service = ChatService(db)
        writer = _CoalescingEventWriter(db, run_id)

        try:
            had_error = False
            last_error_message: Optional[str] = None
            async for chunk in service.chat_agent_stream(
                agent_id=run.agent_id,
                message=run.user_message,
                thread_id=run.thread_id,
                mode=run.mode,
                user_id=run.user_id,
            ):
                if isinstance(chunk, dict) and chunk.get("error"):
                    had_error = True
                    err = chunk.get("error")
                    if isinstance(err, dict):
                        last_error_message = str(err.get("message") or "") or last_error_message
                writer.add_chunk(chunk)

            if had_error:
                run_repo.mark_error(run_id, last_error_message or "unknown error")
            else:
                run_repo.mark_completed(run_id)
            writer.finish({"done": True})
        except Exception as e:
            logger.exception("Chat run failed: run_id=%s", run_id)
            run_repo.mark_error(run_id, str(e) or repr(e))
            writer.finish(
                {
                    "error": {"type": type(e).__name__, "message": str(e) or repr(e)},
                    "done": True,
                }
            )
    finally:
        db.close()
