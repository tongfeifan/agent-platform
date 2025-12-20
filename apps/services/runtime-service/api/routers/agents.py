import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.dependencies import get_db
from schemas.runtime import ChatHistoryResponse, ChatMessage, ChatRequest
from services.agent_runtime_service import AgentRuntimeService

router = APIRouter()


@router.post("/agents/{agent_id}/chat")
async def chat_agent(
    agent_id: int,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """与智能体聊天（流式响应，适配 antdesign/x）"""
    service = AgentRuntimeService(db)

    # 获取消息内容和 thread_id
    message = chat_request.get_message()
    thread_id = chat_request.thread_id
    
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
        async for chunk in service.chat_agent_stream(agent_id, message, thread_id):
            # 格式化为 SSE 格式：id:1\ndata: {json}\n\n
            chunk_id = chunk.get("id", 0)
            yield f"id:{chunk_id}\ndata: {json.dumps(chunk)}\n\n"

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
    db: Session = Depends(get_db),
) -> ChatHistoryResponse:
    """获取聊天历史"""
    service = AgentRuntimeService(db)
    
    if not thread_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="thread_id is required",
        )
    
    messages_data = await service.get_chat_history(agent_id, thread_id)
    
    # 将字典列表转换为 ChatMessage 对象列表
    messages = [ChatMessage(**msg) for msg in messages_data]
    
    return ChatHistoryResponse(messages=messages)

