import asyncio
import json
import time
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.dependencies import get_db
from schemas.runtime import (
    ChatHistoryResponse,
    ChatMessage,
    ChatRequest,
    ChatRunCreateResponse,
    PublishedAgentDetailResponse,
    PublishedAgentResponse,
    ThreadListResponse,
)
from services.chat_service import ChatService as AgentRuntimeService
from services.chat_run_worker import start_chat_run
from packages.common.repositories.chat_thread_repository import ChatThreadRepository
from packages.common.repositories.chat_run_repository import ChatRunRepository
from packages.common.repositories.chat_run_event_repository import ChatRunEventRepository
from packages.common.auth.user_mapping import get_or_create_user_by_cloudbase

router = APIRouter()


@router.get("/agents/published", response_model=List[PublishedAgentResponse])
async def get_published_agents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[PublishedAgentResponse]:
    """获取已发布的智能体列表"""
    service = AgentRuntimeService(db)
    agents = service.repository.get_published_agents(skip=skip, limit=limit)
    return [PublishedAgentResponse.model_validate(agent) for agent in agents]


@router.get("/agents/{agent_id}", response_model=PublishedAgentDetailResponse)
async def get_published_agent_detail(
    agent_id: int,
    db: Session = Depends(get_db),
) -> PublishedAgentDetailResponse:
    """获取已发布智能体的必要信息（用于公开对话页）"""
    service = AgentRuntimeService(db)
    agent = service.repository.get_published_agent(agent_id)
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found",
        )
    return PublishedAgentDetailResponse.model_validate(agent)


@router.post("/agents/{agent_id}/chat")
async def chat_agent(
    agent_id: int,
    chat_request: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """与智能体聊天（流式响应，适配 antdesign/x）
    
    mode 参数说明：
    - "published": 使用已发布版本的配置（默认）
    - "debug": 使用当前编辑态的配置（用于调试未发布的 agent）
    """
    service = AgentRuntimeService(db)
    cloudbase_uid = getattr(request.state, "cloudbase_uid", None)
    phone_number = getattr(request.state, "cloudbase_phone_number", None)
    nick_name = getattr(request.state, "cloudbase_nick_name", None)
    trace_id = getattr(request.state, "trace_id", None)

    # 获取消息内容、thread_id 和 mode
    message = chat_request.get_message()
    thread_id = chat_request.thread_id
    mode = chat_request.mode
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message or query is required",
        )
    
    if not thread_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="thread_id is required",
        )

    if not cloudbase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    user = get_or_create_user_by_cloudbase(
        db,
        cloudbase_uid=cloudbase_uid,
        phone_number=phone_number,
        nick_name=nick_name,
    )

    async def generate_stream():
        """生成 SSE 流式响应（适配 antdesign/x）"""
        try:
            async for chunk in service.chat_agent_stream(
                agent_id,
                message,
                thread_id,
                mode=mode,
                user_id=user.id,
            ):
                # 格式化为 SSE 格式：id:1\ndata: {json}\n\n
                chunk_id = chunk.get("id", 0)
                yield f"id:{chunk_id}\ndata: {json.dumps(chunk)}\n\n"
        except Exception as e:
            # Keep traceback in logs, but never raise from streaming body iterator.
            import logging
            logging.getLogger(__name__).exception("Unhandled exception in SSE generator")
            try:
                import sentry_sdk

                sentry_sdk.capture_exception(e)
            except Exception:
                pass
            # Never raise from a StreamingResponse body iterator. Yield a final error chunk instead.
            err_chunk = {
                "id": 0,
                "error": {
                    "type": "InternalServerError",
                    "message": "Internal Server Error",
                    "trace_id": trace_id,
                },
                "done": True,
            }
            yield f"id:0\ndata: {json.dumps(err_chunk)}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 nginx 缓冲
        },
    )


@router.post("/agents/{agent_id}/chat/runs", response_model=ChatRunCreateResponse)
async def create_chat_run(
    agent_id: int,
    chat_request: ChatRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ChatRunCreateResponse:
    """创建可续传的聊天运行（用于网关强制 60s 断开的场景）

    返回 run_id，客户端通过 `/api/runtime/chat/runs/{run_id}/events` 拉取增量事件。
    """
    message = chat_request.get_message()
    thread_id = chat_request.thread_id
    mode = chat_request.mode

    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message or query is required",
        )
    if not thread_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="thread_id is required",
        )

    cloudbase_uid = getattr(request.state, "cloudbase_uid", None)
    phone_number = getattr(request.state, "cloudbase_phone_number", None)
    nick_name = getattr(request.state, "cloudbase_nick_name", None)
    if not cloudbase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    user = get_or_create_user_by_cloudbase(
        db,
        cloudbase_uid=cloudbase_uid,
        phone_number=phone_number,
        nick_name=nick_name,
    )
    run_repo = ChatRunRepository(db)
    run = run_repo.create_run(
        agent_id=agent_id,
        user_id=user.id,
        thread_id=thread_id,
        user_message=message,
        mode=mode,
    )

    # Background execution: persist streamed chunks to DB for resumable streaming.
    asyncio.create_task(start_chat_run(run.id))
    return ChatRunCreateResponse(run_id=run.id)


@router.get("/chat/runs/{run_id}/events")
async def stream_chat_run_events(
    run_id: int,
    request: Request,
    after_id: int = Query(0, ge=0, description="从该事件 ID 之后开始续传"),
    max_seconds: int = Query(55, ge=5, le=55, description="单次连接最长持续时间（避免被网关强制断开）"),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """以 SSE 形式流式返回 run 的事件（支持断开续传）"""
    event_repo = ChatRunEventRepository(db)
    run_repo = ChatRunRepository(db)
    cloudbase_uid = getattr(request.state, "cloudbase_uid", None)
    phone_number = getattr(request.state, "cloudbase_phone_number", None)
    nick_name = getattr(request.state, "cloudbase_nick_name", None)
    if not cloudbase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    user = get_or_create_user_by_cloudbase(
        db,
        cloudbase_uid=cloudbase_uid,
        phone_number=phone_number,
        nick_name=nick_name,
    )
    run = run_repo.get(run_id)
    if not run or run.user_id != user.id:
        # Don't leak existence across users.
        raise HTTPException(status_code=404, detail="Run not found")

    async def generate_stream():
        cursor = after_id
        deadline = time.monotonic() + max_seconds

        while time.monotonic() < deadline:
            events = event_repo.list_events_after_id(run_id=run_id, after_id=cursor, limit=500)
            if events:
                for ev in events:
                    cursor = ev.id
                    payload = ev.payload
                    yield f"id:{ev.id}\ndata: {json.dumps(payload)}\n\n"
                    if isinstance(payload, dict) and payload.get("done") is True:
                        return
                continue

            run = run_repo.get(run_id)
            if not run or run.user_id != user.id:
                err = {"error": {"type": "NotFound", "message": "run_id not found"}, "done": True}
                yield f"id:{cursor}\ndata: {json.dumps(err)}\n\n"
                return

            if run.status in {"completed", "error", "canceled"}:
                # No more events. Emit a terminal marker so clients don't reconnect forever.
                if run.status == "error":
                    payload = {
                        "error": {
                            "type": "RunError",
                            "message": run.error_message or "unknown error",
                        },
                        "done": True,
                    }
                else:
                    payload = {"done": True}
                yield f"id:{cursor}\ndata: {json.dumps(payload)}\n\n"
                return

            await asyncio.sleep(0.4)

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/agents/{agent_id}/chathistory")
async def get_chat_history(
    agent_id: int,
    thread_id: str = Query(..., description="会话 ID"),
    mode: str = Query("debug", description="运行模式：debug=调试模式，published=发布模式"),
    request: Request = None,
    db: Session = Depends(get_db),
) -> ChatHistoryResponse:
    """获取聊天历史
    
    mode 参数说明：
    - "debug": 获取调试模式的聊天记录（默认）
    - "published": 获取发布模式的聊天记录
    """
    service = AgentRuntimeService(db)
    cloudbase_uid = getattr(request.state, "cloudbase_uid", None) if request else None
    phone_number = getattr(request.state, "cloudbase_phone_number", None) if request else None
    nick_name = getattr(request.state, "cloudbase_nick_name", None) if request else None
    if not cloudbase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    
    if not thread_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="thread_id is required",
        )
    
    if mode not in ["debug", "published"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="mode must be 'debug' or 'published'",
        )
    
    user = get_or_create_user_by_cloudbase(
        db,
        cloudbase_uid=cloudbase_uid,
        phone_number=phone_number,
        nick_name=nick_name,
    )
    messages_data = await service.get_chat_history(agent_id, user.id, thread_id, mode=mode)
    
    # 将字典列表转换为 ChatMessage 对象列表
    messages = [ChatMessage(**msg) for msg in messages_data]
    
    return ChatHistoryResponse(messages=messages)


@router.get("/agents/{agent_id}/threads", response_model=ThreadListResponse)
async def get_agent_threads(
    agent_id: int,
    mode: str = Query("published", description="运行模式：debug=调试模式，published=发布模式"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
) -> ThreadListResponse:
    """获取智能体的会话列表"""
    thread_repo = ChatThreadRepository(db)
    cloudbase_uid = getattr(request.state, "cloudbase_uid", None) if request else None
    phone_number = getattr(request.state, "cloudbase_phone_number", None) if request else None
    nick_name = getattr(request.state, "cloudbase_nick_name", None) if request else None
    if not cloudbase_uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    user = get_or_create_user_by_cloudbase(
        db,
        cloudbase_uid=cloudbase_uid,
        phone_number=phone_number,
        nick_name=nick_name,
    )
    threads = thread_repo.get_by_agent(agent_id, user.id, mode=mode, skip=skip, limit=limit)
    
    return ThreadListResponse(
        threads=[
            {
                "thread_id": t.thread_id,
                "title": t.title,
                "last_message_at": t.last_message_at,
                "message_count": t.message_count,
                "created_at": t.created_at,
            }
            for t in threads
        ]
    )
