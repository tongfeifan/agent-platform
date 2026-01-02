from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from api.permissions import (
    require_agent_delete,
    require_agent_read,
    require_agent_write,
    require_workspace_write,
)
from packages.common.models.agent import Agent
from packages.common.models.workspace_member import WorkspaceRole
from packages.common.schemas.agent_config import AgentConfig
from schemas.agent import (
    AgentConfigUpdate,
    AgentCreate,
    AgentPublish,
    AgentResponse,
    AgentUpdate,
)
from services.agent_service import AgentService
from services.publish_service import PublishService

router = APIRouter()


def _agent_to_response(agent: Agent, service: AgentService) -> AgentResponse:
    """将 Agent 模型转换为 AgentResponse，确保 config 字段正确序列化"""
    agent_dict = {
        "id": agent.id,
        "name": agent.name,
        "description": agent.description,
        "workspace_id": agent.workspace_id,
        "status": agent.status,
        "version": agent.version,
        "published_at": agent.published_at,
        "authors": [{"id": u.id, "nick_name": u.nick_name} for u in (agent.authors or [])],
        "created_at": agent.created_at,
        "updated_at": agent.updated_at,
        "config": service.deserialize_agent_config(agent.config),
    }
    return AgentResponse.model_validate(agent_dict)


@router.post("/", response_model=AgentResponse, status_code=201)
async def create_agent(
    agent_data: AgentCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> AgentResponse:
    """创建智能体（需要工作空间的DEVELOPER权限）"""
    # 检查工作空间权限
    from api.permissions import get_permission_service

    permission_service = get_permission_service(db)
    current_user_id = request.state.user_id
    permission_service.check_permission(
        agent_data.workspace_id, current_user_id, WorkspaceRole.DEVELOPER
    )

    service = AgentService(db)
    agent = service.create_agent(agent_data, created_by_user_id=current_user_id)
    return _agent_to_response(agent, service)


@router.get("/", response_model=List[AgentResponse])
async def get_agents(
    workspace_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    request: Request = None,
    db: Session = Depends(get_db),
) -> List[AgentResponse]:
    """获取智能体列表（如果指定workspace_id，需要VIEWER权限）"""
    service = AgentService(db)
    agents = service.get_agents(workspace_id=workspace_id, skip=skip, limit=limit)

    # 如果指定了workspace_id，检查权限并过滤
    if request and workspace_id:
        from api.permissions import get_permission_service

        permission_service = get_permission_service(db)
        current_user_id = request.state.user_id
        try:
            permission_service.check_permission(
                workspace_id, current_user_id, WorkspaceRole.VIEWER
            )
        except HTTPException:
            # 没有权限，返回空列表
            return []
    elif request:
        # 如果没有指定workspace_id，过滤掉用户没有权限的agent
        from api.permissions import get_permission_service

        permission_service = get_permission_service(db)
        current_user_id = request.state.user_id
        filtered_agents = []
        for agent in agents:
            try:
                permission_service.check_permission(
                    agent.workspace_id, current_user_id, WorkspaceRole.VIEWER
                )
                filtered_agents.append(agent)
            except HTTPException:
                continue
        agents = filtered_agents

    return [_agent_to_response(agent, service) for agent in agents]


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_read),
) -> AgentResponse:
    """获取智能体（需要VIEWER权限，继承自workspace）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    return _agent_to_response(agent, service)


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int,
    agent_data: AgentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_write),
) -> AgentResponse:
    """更新智能体（需要DEVELOPER权限，继承自workspace）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    updated_agent = service.update_agent(agent_id, agent_data)
    return _agent_to_response(updated_agent, service)


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_delete),
) -> None:
    """删除智能体（需要OWNER权限，继承自workspace）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    service.delete_agent(agent_id)


@router.post("/{agent_id}/publish", response_model=AgentResponse)
async def publish_agent(
    agent_id: int,
    publish_data: AgentPublish,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_write),
) -> AgentResponse:
    """发布智能体（需要DEVELOPER权限）
    
    如果 version 为空，则自动生成下一个正式版本号（Y+1，Z=0）
    如果指定 version，则验证版本号必须大于当前版本号
    """
    agent, _ = agent_and_role
    publish_service = PublishService(db)
    agent_service = AgentService(db)
    published_agent = publish_service.publish_agent(agent_id, publish_data.version)
    return _agent_to_response(published_agent, agent_service)


@router.post("/{agent_id}/unpublish", response_model=AgentResponse)
async def unpublish_agent(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_write),
) -> AgentResponse:
    """取消发布智能体（需要DEVELOPER权限）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    unpublished_agent = service.unpublish_agent(agent_id)
    return _agent_to_response(unpublished_agent, service)


@router.get("/{agent_id}/config", response_model=AgentConfig)
async def get_agent_config(
    agent_id: int,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_read),
) -> AgentConfig:
    """获取智能体配置（需要VIEWER权限）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    config = service.get_agent_config(agent_id)
    if config is None:
        # 如果配置不存在，返回空配置对象供前端编辑
        return AgentConfig(
            tools=[],
            instructions="",
            subagents=[],
        )
    return config


@router.put("/{agent_id}/config", response_model=AgentConfig)
async def update_agent_config(
    agent_id: int,
    config_data: AgentConfigUpdate,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_write),
) -> AgentConfig:
    """更新智能体配置（需要DEVELOPER权限）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    service.update_agent_config(agent_id, config_data.config)
    updated_config = service.get_agent_config(agent_id)
    if updated_config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent config not found",
        )
    return updated_config


@router.post("/{agent_id}/config/validate")
async def validate_agent_config(
    agent_id: int,
    config_data: AgentConfigUpdate,
    request: Request,
    db: Session = Depends(get_db),
    agent_and_role: tuple[Agent, WorkspaceRole] = Depends(require_agent_write),
) -> Dict[str, str]:
    """验证配置有效性（需要DEVELOPER权限）"""
    agent, _ = agent_and_role
    service = AgentService(db)
    try:
        service.validate_agent_config(config_data.config)
        return {"status": "valid", "message": "Configuration is valid"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
