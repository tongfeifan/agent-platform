"""发布服务模块

负责智能体的发布、版本号管理等功能。
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.config.config_manager import (
    deserialize_full_config,
    extract_user_config,
)
from packages.common.models.agent import Agent, AgentStatus
from packages.common.models.agent_version import AgentVersion
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.repositories.agent_version_repository import AgentVersionRepository
from packages.common.utils.version_utils import VersionUtils


class PublishService:
    """发布服务
    
    负责智能体的发布、版本号管理等功能。
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.agent_repository = AgentRepository(db)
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
        agent = self.agent_repository.get(agent_id)
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )
        return agent
    
    def get_next_version(self, agent_id: int, is_debug: bool = False) -> str:
        """获取下一个版本号
        
        Args:
            agent_id: Agent ID
            is_debug: 是否为调试版本
            
        Returns:
            下一个版本号
        """
        agent = self.get_agent(agent_id)
        current_version = agent.version
        
        if is_debug:
            return VersionUtils.get_next_debug_version(current_version)
        else:
            return VersionUtils.get_next_release_version(current_version)
    
    def validate_version_upgrade(self, new_version: str, current_version: Optional[str]) -> tuple[bool, Optional[str]]:
        """验证版本号升级
        
        Args:
            new_version: 新版本号
            current_version: 当前版本号
            
        Returns:
            (is_valid, error_message) 元组
        """
        return VersionUtils.validate_version_upgrade(new_version, current_version)
    
    def _validate_agent_config(self, agent: Agent) -> None:
        """验证智能体配置
        
        Args:
            agent: Agent 实体
            
        Raises:
            HTTPException: 如果配置无效
        """
        # 验证配置必须存在
        if agent.config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent config is required for publishing",
            )
        
        # 验证配置格式
        full_config = deserialize_full_config(agent.config)
        if full_config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent config",
            )
        
        # 验证用户配置部分（使用 AgentService 的验证逻辑）
        from services.agent_service import AgentService
        
        agent_service = AgentService(self.db)
        user_config = extract_user_config(full_config)
        try:
            agent_service.validate_agent_config(user_config)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
    
    def publish_agent(self, agent_id: int, version: Optional[str] = None) -> Agent:
        """发布智能体 - 创建版本快照并更新发布状态
        
        Args:
            agent_id: Agent ID
            version: 版本号，如果为 None 则自动生成下一个正式版本号
            
        Returns:
            更新后的 Agent
        """
        try:
            # 1. 获取 Agent 实体
            agent = self.get_agent(agent_id)

            # 2. 验证配置
            self._validate_agent_config(agent)

            # 3. 处理版本号
            if version is None:
                # 自动生成下一个正式版本号
                version = self.get_next_version(agent_id, is_debug=False)
            else:
                # 验证用户指定的版本号
                is_valid, error_message = self.validate_version_upgrade(version, agent.version)
                if not is_valid:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=error_message or "Invalid version",
                    )

            # 4. 如果已有发布版本，先取消发布（只保留一个发布版本）
            if agent.status == AgentStatus.PUBLISHED and agent.published_version_id:
                self.agent_repository.update(
                    agent_id,
                    status=AgentStatus.DRAFT,
                    published_version_id=None,
                    commit=False,
                )
                # 注意：不删除 AgentVersion 记录，保留历史

            # 5. 创建版本快照（冻结当前配置）
            published_at = datetime.now(timezone.utc)
            agent_version = AgentVersion(
                agent_id=agent_id,
                version=version,
                config=agent.config,  # 冻结当前编辑态配置
                published_at=published_at,
            )
            self.db.add(agent_version)
            self.db.flush()  # 获取 version_id

            # 6. 更新 Agent 状态和版本信息
            updated_agent = self.agent_repository.update(
                agent_id,
                status=AgentStatus.PUBLISHED,
                version=version,
                published_at=published_at,
                published_version_id=agent_version.id,
                commit=False,
            )

            if not updated_agent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Agent not found",
                )

            # 7. 提交事务（显式提交，确保多表写入的原子性）
            self.db.commit()
            return updated_agent
        except Exception:
            self.db.rollback()
            raise
