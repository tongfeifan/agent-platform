import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.dependencies import get_db
from schemas.runtime import ChatHistoryResponse, ChatMessage, ChatRequest, PublishedAgentResponse, ThreadListResponse
from services.chat_service import ChatService as AgentRuntimeService
from packages.common.repositories.chat_thread_repository import ChatThreadRepository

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


@router.post("/agents/{agent_id}/chat")
async def chat_agent(
    agent_id: int,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """与智能体聊天（流式响应，适配 antdesign/x）
    
    mode 参数说明：
    - "published": 使用已发布版本的配置（默认）
    - "debug": 使用当前编辑态的配置（用于调试未发布的 agent）
    """
    service = AgentRuntimeService(db)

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

    async def generate_stream():
        """生成 SSE 流式响应（适配 antdesign/x）"""
        try:
            async for chunk in service.chat_agent_stream(agent_id, message, thread_id, mode=mode):
                # 格式化为 SSE 格式：id:1\ndata: {json}\n\n
                chunk_id = chunk.get("id", 0)
                yield f"id:{chunk_id}\ndata: {json.dumps(chunk)}\n\n"
        except Exception as e:
            # Keep traceback in logs, but never raise from streaming body iterator.
            import logging
            logging.getLogger(__name__).exception("Unhandled exception in SSE generator")
            # Never raise from a StreamingResponse body iterator. Yield a final error chunk instead.
            err_msg = str(e) or repr(e)
            err_chunk = {"id": 0, "text": f"\n[Error: {type(e).__name__}: {err_msg}]"}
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


@router.get("/agents/{agent_id}/chathistory")
async def get_chat_history(
    agent_id: int,
    thread_id: str = Query(..., description="会话 ID"),
    mode: str = Query("debug", description="运行模式：debug=调试模式，published=发布模式"),
    db: Session = Depends(get_db),
) -> ChatHistoryResponse:
    """获取聊天历史
    
    mode 参数说明：
    - "debug": 获取调试模式的聊天记录（默认）
    - "published": 获取发布模式的聊天记录
    """
    service = AgentRuntimeService(db)
    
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
    
    messages_data = await service.get_chat_history(agent_id, thread_id, mode=mode)
    
    # 将字典列表转换为 ChatMessage 对象列表
    messages = [ChatMessage(**msg) for msg in messages_data]
    
    return ChatHistoryResponse(messages=messages)


@router.get("/agents/{agent_id}/threads", response_model=ThreadListResponse)
async def get_agent_threads(
    agent_id: int,
    mode: str = Query("published", description="运行模式：debug=调试模式，published=发布模式"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ThreadListResponse:
    """获取智能体的会话列表"""
    thread_repo = ChatThreadRepository(db)
    threads = thread_repo.get_by_agent(agent_id, mode=mode, skip=skip, limit=limit)
    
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
