from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from api.dependencies import get_db
from packages.common.models.user import User
from packages.common.models.agent import Agent, AgentStatus
from packages.common.repositories.user_repository import UserRepository
from schemas.public import CreatorPageResponse, CreatorProfileResponse, PublicAgentResponse

router = APIRouter()

@router.get("/creators/{username}", response_model=CreatorPageResponse)
async def get_creator_page(
    username: str,
    db: Session = Depends(get_db),
) -> CreatorPageResponse:
    """获取创作者主页公开信息"""
    user_repo = UserRepository(db)
    user = user_repo.get_by_username(username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Creator not found",
        )

    # 获取用户发布的智能体
    # 这里假设我们只展示已发布的智能体
    # authored_agents 包含了该用户作为作者的所有智能体
    # 我们需要过滤出 status=PUBLISHED 的
    
    published_agents = [
        agent for agent in user.authored_agents 
        if agent.status == AgentStatus.PUBLISHED
    ]
    
    # 转换为响应模型
    agent_responses = []
    for agent in published_agents:
        agent_responses.append(
            PublicAgentResponse(
                id=agent.id,
                name=agent.name,
                description=agent.description,
                tags=agent.tags or [],
                example_questions=agent.example_questions or [],
                example_dialogue=agent.example_dialogue,
                is_featured=agent.is_featured,
                use_count=agent.use_count,
                version=agent.version,
                published_at=agent.published_at,
            )
        )
    
    # 分离精选智能体（取前3个is_featured=True的）
    featured_agents = [a for a in agent_responses if a.is_featured][:3]
    
    # 构建创作者配置
    creator_profile = CreatorProfileResponse(
        username=user.username,
        nick_name=user.nick_name,
        avatar_url=user.avatar_url,
        positioning=user.positioning,
        bio=user.bio,
        expertise_tags=user.expertise_tags or [],
        external_links=user.external_links or [],
    )
    
    return CreatorPageResponse(
        creator=creator_profile,
        featured_agents=featured_agents,
        all_agents=agent_responses, # 全部智能体列表
    )


