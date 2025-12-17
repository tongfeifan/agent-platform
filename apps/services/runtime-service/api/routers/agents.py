from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from api.dependencies import get_db
from packages.common.models.agent import Agent
from schemas.agent import AgentResponse
from schemas.runtime import AgentRunRequest, AgentRunResponse, ChatRequest
from services.agent_runtime_service import AgentRuntimeService

router = APIRouter()


def _agent_to_response(agent: Agent, service: AgentRuntimeService) -> AgentResponse:
    """将 Agent 模型转换为 AgentResponse"""
    agent_dict = {
        "id": agent.id,
        "name": agent.name,
        "description": agent.description,
        "workspace_id": agent.workspace_id,
        "status": agent.status,
        "version": agent.version,
        "published_at": agent.published_at,
        "created_at": agent.created_at,
        "updated_at": agent.updated_at,
    }
    return AgentResponse.model_validate(agent_dict)


@router.get("/agents/published", response_model=List[AgentResponse])
async def get_published_agents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
) -> List[AgentResponse]:
    """获取已发布的智能体列表"""
    service = AgentRuntimeService(db)
    agents = service.get_published_agents(skip=skip, limit=limit)
    return [_agent_to_response(agent, service) for agent in agents]


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_published_agent(
    agent_id: int,
    db: Session = Depends(get_db),
) -> AgentResponse:
    """获取已发布的智能体详情"""
    service = AgentRuntimeService(db)
    agent = service.get_published_agent(agent_id)
    return _agent_to_response(agent, service)


@router.post("/agents/{agent_id}/run", response_model=AgentRunResponse)
async def run_agent(
    agent_id: int,
    run_request: AgentRunRequest,
    db: Session = Depends(get_db),
) -> AgentRunResponse:
    """运行智能体"""
    service = AgentRuntimeService(db)
    result = service.run_agent(agent_id, run_request.input_data)
    return AgentRunResponse(
        agent_id=agent_id,
        result=result,
    )


@router.post("/agents/{agent_id}/chat")
async def chat_agent(
    agent_id: int,
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """与智能体聊天（流式响应，适配 antdesign/x）"""
    service = AgentRuntimeService(db)

    # 获取消息内容
    message = chat_request.get_message()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message or query is required",
        )

    async def generate_stream():
        """生成 SSE 流式响应（适配 antdesign/x）"""
        async for chunk in service.chat_agent_stream(agent_id, message):
            # 格式化为 SSE 格式：id:1\ndata: "content"\n\n
            chunk_id = chunk.get("id", 0)
            chunk_data = chunk.get("data", "")
            # data 字段直接是字符串内容，不需要 JSON 转义
            yield f"id:{chunk_id}\ndata: {chunk_data}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 nginx 缓冲
        },
    )

