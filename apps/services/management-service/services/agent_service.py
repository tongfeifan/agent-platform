from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.agent import Agent, AgentStatus
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.schemas.agent_config import AgentConfig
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
        # 验证 LLM 配置
        if not config.llm.provider:
            raise ValueError("LLM provider is required")
        if not config.llm.model:
            raise ValueError("LLM model is required")

        # 验证工具配置
        tool_names = {tool.name for tool in config.tools}
        for subagent in config.subagents:
            for tool_name in subagent.tools:
                if tool_name not in tool_names:
                    raise ValueError(f"Tool '{tool_name}' not found in tools list")

        # 验证指令不为空
        if not config.instructions or not config.instructions.strip():
            raise ValueError("Instructions cannot be empty")

    def _serialize_config(self, config: Optional[AgentConfig]) -> Optional[Dict[str, Any]]:
        """序列化配置为字典（用于存储到数据库）"""
        if config is None:
            return None
        return config.model_dump()

    def _deserialize_config(self, config_data: Optional[Dict[str, Any]]) -> Optional[AgentConfig]:
        """反序列化配置（从数据库读取）"""
        if config_data is None:
            return None
        return AgentConfig.model_validate(config_data)

    def create_agent(self, agent_data: AgentCreate) -> Agent:
        """创建智能体"""
        # 验证工作空间是否存在
        workspace_service = WorkspaceService(self.db)
        workspace_service.get_workspace(agent_data.workspace_id)

        # 验证配置（如果提供）
        if agent_data.config is not None:
            self.validate_agent_config(agent_data.config)

        # 序列化配置
        create_data = agent_data.model_dump()
        if create_data.get("config") is not None:
            create_data["config"] = self._serialize_config(agent_data.config)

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
        self.get_agent(agent_id)

        # 验证配置（如果提供）
        if agent_data.config is not None:
            self.validate_agent_config(agent_data.config)

        # 序列化配置
        update_data = agent_data.model_dump(exclude_unset=True)
        if "config" in update_data and update_data["config"] is not None:
            update_data["config"] = self._serialize_config(agent_data.config)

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
        
        config = self._deserialize_config(agent.config)
        if config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent config",
            )
        
        self.validate_agent_config(config)
        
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

    def update_agent_config(self, agent_id: int, config: AgentConfig) -> Agent:
        """更新智能体配置"""
        agent = self.get_agent(agent_id)
        
        # 验证配置
        self.validate_agent_config(config)
        
        # 序列化并更新配置
        updated_agent = self.repository.update(
            agent_id,
            config=self._serialize_config(config),
        )
        if not updated_agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return updated_agent

    def get_agent_config(self, agent_id: int) -> Optional[AgentConfig]:
        """获取智能体配置"""
        agent = self.get_agent(agent_id)
        return self._deserialize_config(agent.config)

    def deserialize_agent_config(self, config_data: Optional[Dict[str, Any]]) -> Optional[AgentConfig]:
        """反序列化配置（公共方法）"""
        return self._deserialize_config(config_data)

