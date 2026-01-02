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
from packages.common.models.user import User
from packages.common.models.workspace_member import WorkspaceRole
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.repositories.user_repository import UserRepository
from packages.common.repositories.workspace_member_repository import WorkspaceMemberRepository
from packages.common.schemas.agent_config import AgentConfig, FullAgentConfig
from packages.common.utils.version_utils import VersionUtils
from schemas.agent import AgentCreate, AgentUpdate
from services.base import BaseService
from services.workspace_service import WorkspaceService


class AgentService(BaseService[AgentRepository]):
    """智能体服务"""

    INITIAL_CONFIG_VERSION = "0.0.1"

    def __init__(self, db: Session):
        repository = AgentRepository(db)
        super().__init__(repository)
        self.db = db

    def validate_agent_config(self, config: AgentConfig) -> None:
        """验证智能体配置（仅验证用户配置部分）"""
        # 验证名称不为空
        if not config.name or not config.name.strip():
            raise ValueError("Name cannot be empty")
        
        # 验证描述不为空
        if not config.description or not config.description.strip():
            raise ValueError("Description cannot be empty")
        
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

    def _resolve_author_users(self, workspace_id: int, author_ids: list[int]) -> list[User]:
        """解析 author_ids -> User 列表，并校验必须属于 workspace。"""
        unique_author_ids: list[int] = []
        seen: set[int] = set()
        for user_id in author_ids:
            if user_id in seen:
                continue
            seen.add(user_id)
            unique_author_ids.append(user_id)

        if not unique_author_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="author_ids cannot be empty",
            )

        member_repo = WorkspaceMemberRepository(self.db)
        user_repo = UserRepository(self.db)
        authors: list[User] = []
        for user_id in unique_author_ids:
            if not member_repo.get_by_workspace_and_user(workspace_id, user_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"User {user_id} is not a member of this workspace",
                )
            user = user_repo.get(user_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"User {user_id} not found",
                )
            authors.append(user)
        return authors

    def create_agent(self, agent_data: AgentCreate, *, created_by_user_id: int | None = None) -> Agent:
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
                name=agent_data.name,
                description=agent_data.description or "",
                tools=[],
                instructions="",
                subagents=[],
            )

        # 获取系统配置并合并
        system_config = get_system_config()
        full_config = merge_configs(user_config, system_config)

        # 序列化完整配置
        create_data = agent_data.model_dump(exclude={"author_ids"})
        create_data["config"] = self._serialize_config(full_config)
        create_data["version"] = self.INITIAL_CONFIG_VERSION

        requested_author_ids = agent_data.author_ids
        if not requested_author_ids:
            if created_by_user_id is not None:
                requested_author_ids = [created_by_user_id]
            else:
                member_repo = WorkspaceMemberRepository(self.db)
                members = member_repo.get_by_workspace_id(agent_data.workspace_id)
                owner = next((m for m in members if m.role == WorkspaceRole.OWNER), None)
                if not owner:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Workspace has no OWNER to assign as agent author",
                    )
                requested_author_ids = [owner.user_id]
        authors = self._resolve_author_users(agent_data.workspace_id, requested_author_ids)

        agent = self.repository.create(commit=False, **create_data)
        agent.authors = authors
        self.db.commit()
        self.db.refresh(agent)
        return agent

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
        author_ids = update_data.pop("author_ids", None)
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
            
            # 更新配置时，自动递增调试版本号
            if agent.version:
                next_version = VersionUtils.get_next_debug_version(agent.version)
            else:
                next_version = self.INITIAL_CONFIG_VERSION
            update_data["version"] = next_version

        for key, value in update_data.items():
            setattr(agent, key, value)

        if author_ids is not None:
            agent.authors = self._resolve_author_users(agent.workspace_id, author_ids)

        self.db.commit()
        self.db.refresh(agent)
        return agent

    def delete_agent(self, agent_id: int) -> bool:
        """删除智能体"""
        self.get_agent(agent_id)
        return self.repository.delete(agent_id)


    def unpublish_agent(self, agent_id: int) -> Agent:
        """取消发布智能体"""
        agent = self.get_agent(agent_id)
        
        # 检查是否已经是草稿状态
        if agent.status == AgentStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent is already in draft status",
            )
        
        # 更新状态为草稿，清除发布版本关联
        updated_agent = self.repository.update(
            agent_id,
            status=AgentStatus.DRAFT,
            published_at=None,
            published_version_id=None,
        )
        if not updated_agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        # 注意：不删除 AgentVersion 记录，保留历史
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
        
        # 更新配置时，自动递增调试版本号
        if agent.version:
            next_version = VersionUtils.get_next_debug_version(agent.version)
        else:
            next_version = self.INITIAL_CONFIG_VERSION
        
        # 序列化并更新配置和版本号
        updated_agent = self.repository.update(
            agent_id,
            config=self._serialize_config(full_config),
            version=next_version,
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
