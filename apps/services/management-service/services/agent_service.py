from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.config.config_manager import (
    deserialize_full_config,
    extract_user_config,
    merge_configs,
    serialize_full_config,
)
from packages.common.config.system_config import get_system_config
from packages.common.models.agent import Agent, AgentStatus
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.schemas.agent_config import AgentConfig, FullAgentConfig
from schemas.agent import AgentCreate, AgentUpdate
from services.base import BaseService
from services.workspace_service import WorkspaceService


class AgentService(BaseService[AgentRepository]):
    """智能体服务"""

    def __init__(self, db: Session):
        repository = AgentRepository(db)
        super().__init__(repository)
        self.db = db

    def validate_agent_config(self, config: AgentConfig) -> None:
        """验证智能体配置（仅验证用户配置部分）"""
        # 验证工具配置
        tool_names = {tool.name for tool in config.tools}
        for subagent in config.subagents:
            for tool_name in subagent.tools:
                if tool_name not in tool_names:
                    raise ValueError(f"Tool '{tool_name}' not found in tools list")

        # 验证指令不为空
        if not config.instructions or not config.instructions.strip():
            raise ValueError("Instructions cannot be empty")

    def _serialize_config(self, config: Optional[FullAgentConfig]) -> Optional[Dict[str, Any]]:
        """序列化配置为字典（用于存储到数据库）"""
        return serialize_full_config(config)

    def _deserialize_config(self, config_data: Optional[Dict[str, Any]]) -> Optional[FullAgentConfig]:
        """反序列化配置（从数据库读取）"""
        return deserialize_full_config(config_data)
    
    def _get_user_config(self, config_data: Optional[Dict[str, Any]]) -> Optional[AgentConfig]:
        """从数据库配置中提取用户配置（用于API响应）"""
        full_config = self._deserialize_config(config_data)
        if full_config is None:
            return None
        return extract_user_config(full_config)

    def create_agent(self, agent_data: AgentCreate) -> Agent:
        """创建智能体"""
        # 验证工作空间是否存在
        workspace_service = WorkspaceService(self.db)
        workspace_service.get_workspace(agent_data.workspace_id)

        # 验证用户配置（如果提供）
        user_config = agent_data.config
        if user_config is not None:
            self.validate_agent_config(user_config)
        else:
            # 如果没有提供配置，创建默认用户配置
            user_config = AgentConfig(
                tools=[],
                instructions="",
                subagents=[],
            )

        # 获取系统配置并合并
        system_config = get_system_config()
        full_config = merge_configs(user_config, system_config)

        # 序列化完整配置
        create_data = agent_data.model_dump()
        create_data["config"] = self._serialize_config(full_config)

        return self.repository.create(**create_data)

    def get_agent(self, agent_id: int) -> Agent:
        """获取智能体"""
        agent = self.repository.get(agent_id)
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return agent

    def get_agents(
        self, workspace_id: Optional[int] = None, skip: int = 0, limit: int = 100
    ) -> List[Agent]:
        """获取智能体列表"""
        if workspace_id:
            return self.repository.get_by_workspace_id(workspace_id, skip=skip, limit=limit)
        return self.repository.get_all(skip=skip, limit=limit)

    def update_agent(self, agent_id: int, agent_data: AgentUpdate) -> Agent:
        """更新智能体"""
        agent = self.get_agent(agent_id)

        # 处理配置更新
        update_data = agent_data.model_dump(exclude_unset=True)
        if "config" in update_data and update_data["config"] is not None:
            # 验证用户配置
            user_config = agent_data.config
            self.validate_agent_config(user_config)
            
            # 从现有配置中提取系统配置，保护系统配置不被覆盖
            existing_full_config = self._deserialize_config(agent.config)
            if existing_full_config is None:
                # 如果没有现有配置，使用默认系统配置
                system_config = get_system_config()
            else:
                # 保留现有系统配置
                system_config = existing_full_config.system_config
            
            # 合并用户配置和系统配置
            full_config = merge_configs(user_config, system_config)
            update_data["config"] = self._serialize_config(full_config)

        updated_agent = self.repository.update(agent_id, **update_data)
        if not updated_agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return updated_agent

    def delete_agent(self, agent_id: int) -> bool:
        """删除智能体"""
        self.get_agent(agent_id)
        return self.repository.delete(agent_id)

    def publish_agent(self, agent_id: int, version: str) -> Agent:
        """发布智能体"""
        agent = self.get_agent(agent_id)
        
        # 检查是否已经是已发布状态
        if agent.status == AgentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent is already published",
            )
        
        # 发布前验证配置必须存在且有效
        if agent.config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent config is required for publishing",
            )
        
        full_config = self._deserialize_config(agent.config)
        if full_config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent config",
            )
        
        # 验证用户配置部分
        user_config = extract_user_config(full_config)
        self.validate_agent_config(user_config)
        
        # 更新状态和版本信息
        updated_agent = self.repository.update(
            agent_id,
            status=AgentStatus.PUBLISHED,
            version=version,
            published_at=datetime.now(timezone.utc),
        )
        if not updated_agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return updated_agent

    def unpublish_agent(self, agent_id: int) -> Agent:
        """取消发布智能体"""
        agent = self.get_agent(agent_id)
        
        # 检查是否已经是草稿状态
        if agent.status == AgentStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent is already in draft status",
            )
        
        # 更新状态为草稿
        updated_agent = self.repository.update(
            agent_id,
            status=AgentStatus.DRAFT,
            published_at=None,
        )
        if not updated_agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return updated_agent

    def update_agent_config(self, agent_id: int, user_config: AgentConfig) -> Agent:
        """更新智能体配置（只更新用户配置部分）"""
        agent = self.get_agent(agent_id)
        
        # 验证用户配置
        self.validate_agent_config(user_config)
        
        # 从现有配置中提取系统配置，保护系统配置不被覆盖
        existing_full_config = self._deserialize_config(agent.config)
        if existing_full_config is None:
            # 如果没有现有配置，使用默认系统配置
            system_config = get_system_config()
        else:
            # 保留现有系统配置
            system_config = existing_full_config.system_config
        
        # 合并用户配置和系统配置
        full_config = merge_configs(user_config, system_config)
        
        # 序列化并更新配置
        updated_agent = self.repository.update(
            agent_id,
            config=self._serialize_config(full_config),
        )
        if not updated_agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return updated_agent

    def get_agent_config(self, agent_id: int) -> Optional[AgentConfig]:
        """获取智能体配置（只返回用户配置部分）"""
        agent = self.get_agent(agent_id)
        return self._get_user_config(agent.config)

    def deserialize_agent_config(self, config_data: Optional[Dict[str, Any]]) -> Optional[AgentConfig]:
        """反序列化配置（公共方法，返回用户配置）"""
        return self._get_user_config(config_data)

