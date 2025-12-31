"""Agent 执行器模块

职责：
- 加载 Agent 配置 (load_agent_config)
- 创建/获取 Agent 实例 (get_or_create_agent_instance)
- 缓存管理接口 (invalidate_agent_cache, clear_agent_cache)
"""

import logging
from typing import TYPE_CHECKING, Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph

from packages.common.config.config_manager import deserialize_full_config
from packages.common.config.runtime_config import RuntimeConfig
from packages.common.models.agent import Agent, AgentStatus
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.repositories.agent_version_repository import AgentVersionRepository
from packages.common.schemas.agent_config import FullAgentConfig

from services.agent_instance_cache import get_cache
from services.llm_adapter import (
    create_checkpointer_async,
    create_deep_agent_from_config,
)

logger = logging.getLogger(__name__)


class AgentExecutor:
    """Agent 执行器
    
    负责 Agent 配置加载、实例创建和缓存管理。
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.repository = AgentRepository(db)
        self.version_repository = AgentVersionRepository(db)
    
    def get_agent(self, agent_id: int) -> Agent:
        """获取 Agent 实体
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Agent 实体
            
        Raises:
            HTTPException: 如果 Agent 不存在
        """
        agent = self.repository.get(agent_id)
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return agent
    
    def load_agent_config(self, agent: Agent, mode: str = "published") -> FullAgentConfig:
        """加载智能体完整配置（包含用户配置和系统配置）
        
        Args:
            agent: Agent 实例
            mode: 运行模式 - "published" 使用已发布版本配置，"debug" 使用编辑态配置
            
        Returns:
            FullAgentConfig: 完整的智能体配置
            
        Raises:
            HTTPException: 配置无效或模式不正确
        """
        config_json = None
        
        if mode == "published":
            # 发布模式：从 AgentVersion 读取冻结的配置
            if agent.status != AgentStatus.PUBLISHED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Agent is not published. Use mode='debug' to run draft agents.",
                )
            
            if not agent.published_version_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Agent has no published version",
                )
            
            # 获取已发布版本
            agent_version = self.version_repository.get(agent.published_version_id)
            if not agent_version:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Published version not found",
                )
            
            config_json = agent_version.config
            
        elif mode == "debug":
            # 调试模式：从 Agent.config 读取编辑态配置
            config_json = agent.config
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid mode: {mode}. Must be 'published' or 'debug'.",
            )
        
        if config_json is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent config is required for running",
            )
        
        full_config = deserialize_full_config(config_json)
        if full_config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent config",
            )
        
        return full_config
    
    def get_runtime_config(self, full_config: FullAgentConfig) -> dict[str, Any]:
        """生成系统运行时配置
        
        Args:
            full_config: 完整配置
            
        Returns:
            运行时配置字典
        """
        return RuntimeConfig.get_runtime_config(full_config)
    
    def get_current_version(self, agent: Agent, mode: str = "published") -> str | None:
        """获取当前版本号
        
        根据运行模式返回相应的版本号：
        - mode="published": 返回 AgentVersion.version（已发布版本的版本号）
        - mode="debug": 返回 Agent.version（编辑态配置的版本号）
        
        Args:
            agent: Agent 实例
            mode: 运行模式 - "published" 或 "debug"
            
        Returns:
            版本号，如果不存在则返回 None
        """
        if mode == "published":
            # 发布模式：从 AgentVersion 获取版本号
            if not agent.published_version_id:
                return None
            
            agent_version = self.version_repository.get(agent.published_version_id)
            if not agent_version:
                return None
            
            return agent_version.version
        
        elif mode == "debug":
            # 调试模式：Agent.version 不会随 config 编辑自动变化。
            # 为避免复用旧的缓存实例，这里将 updated_at 纳入版本 key，
            # 使得每次保存配置（updated_at 更新）都会触发缓存失效与实例重建。
            base_version = agent.version or "draft"
            updated_at = agent.updated_at.isoformat() if getattr(agent, "updated_at", None) else "unknown"
            return f"{base_version}@{updated_at}"
        
        else:
            # 无效的模式，返回 None
            return None
    
    async def get_or_create_agent_instance(
        self,
        agent_id: int,
        full_config: FullAgentConfig,
        runtime_config: dict[str, Any],
        version: str | None = None,
        mode: str = "published",
    ) -> "CompiledStateGraph[Any, Any, Any, Any]":
        """获取或创建 Agent 实例（带缓存和版本号校验）
        
        注意：这是异步方法，因为需要创建异步 checkpointer。
        
        Args:
            agent_id: Agent ID
            full_config: 完整配置
            runtime_config: 运行时配置
            version: 版本号（可选，如果不提供则从数据库获取）
            mode: 运行模式
            
        Returns:
            编译后的 Agent 实例
        """
        cache = get_cache()
        
        # 获取 Agent 实体以获取当前版本号
        agent = self.get_agent(agent_id)
        current_version = self.get_current_version(agent, mode=mode)
        
        # 使用当前版本号作为缓存 key（确保版本号正确）
        cache_version = current_version or version
        
        # 尝试从缓存获取（带版本号校验）
        cached_instance = cache.get(
            agent_id,
            version=cache_version,
            mode=mode,
            current_version=current_version,
        )
        if cached_instance is not None:
            logger.debug(
                f"Using cached agent instance for agent_id={agent_id}, "
                f"version={cache_version}, mode={mode}"
            )
            return cached_instance
        
        # 缓存未命中或版本号已更新，创建新实例
        logger.info(
            f"Creating new agent instance for agent_id={agent_id}, "
            f"version={cache_version}, mode={mode}, current_version={current_version}"
        )
        try:
            # 创建异步 checkpointer
            checkpointer = await create_checkpointer_async()
            
            # 创建 Agent 实例
            agent_instance = create_deep_agent_from_config(
                full_config=full_config,
                runtime_config=runtime_config,
                checkpointer=checkpointer,
            )
            
            # 存入缓存（使用当前版本号作为 key 和校验值）
            cache.set(
                agent_id,
                agent_instance,
                version=cache_version,
                mode=mode,
                cached_version=current_version,
            )
            
            return agent_instance
        except Exception as e:
            logger.error(f"Failed to create agent instance for agent_id={agent_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize agent: {str(e)}",
            )
    
    def invalidate_agent_cache(
        self,
        agent_id: int,
        version: str | None = None,
        mode: str | None = None,
    ) -> None:
        """使特定智能体的缓存失效
        
        Args:
            agent_id: Agent ID
            version: 版本号，None 表示失效该 agent 的所有版本
            mode: 运行模式，None 表示失效该 agent 的所有模式
        """
        cache = get_cache()
        cache.invalidate(agent_id, version=version, mode=mode)
        logger.info(
            f"Invalidated cache for agent_id={agent_id}, version={version}, mode={mode}"
        )
    
    def clear_agent_cache(self) -> None:
        """清空所有缓存"""
        cache = get_cache()
        cache.clear()
        logger.info("Cleared all agent cache")
