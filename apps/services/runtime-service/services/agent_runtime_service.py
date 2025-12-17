import asyncio
from typing import Any, AsyncGenerator, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from config.runtime_config import RuntimeConfig
from packages.common.models.agent import Agent
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.schemas.agent_config import AgentConfig


class AgentRuntimeService:
    """智能体运行服务"""

    def __init__(self, db: Session):
        self.repository = AgentRepository(db)

    def _deserialize_config(self, config_data: Optional[Dict[str, Any]]) -> Optional[AgentConfig]:
        """反序列化配置（从数据库读取）"""
        if config_data is None:
            return None
        return AgentConfig.model_validate(config_data)

    def _load_agent_config(self, agent: Agent) -> AgentConfig:
        """加载智能体配置"""
        if agent.config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent config is required for running",
            )
        config = self._deserialize_config(agent.config)
        if config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent config",
            )
        return config

    def _initialize_agent_from_config(
        self, agent_config: AgentConfig, runtime_config: Dict[str, Any]
    ) -> Any:
        """从配置初始化 DeepAgent（占位实现，等待实际集成 DeepAgents）"""
        # TODO: 实现实际的智能体初始化逻辑
        # 使用 agent_config 和 runtime_config 创建 DeepAgent 实例
        # return create_deep_agent(
        #     tools=agent_config.tools,
        #     instructions=agent_config.instructions,
        #     subagents=agent_config.subagents,
        #     max_iterations=runtime_config["max_iterations"],
        #     memory_config=runtime_config["memory_config"],
        #     ...
        # )
        return None

    def get_published_agents(self, skip: int = 0, limit: int = 100) -> List:
        """获取已发布的智能体列表"""
        return self.repository.get_published_agents(skip=skip, limit=limit)

    def get_published_agent(self, agent_id: int):
        """获取单个已发布的智能体"""
        agent = self.repository.get_published_agent(agent_id)
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published agent not found",
            )
        return agent

    def run_agent(self, agent_id: int, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """运行智能体"""
        # 验证智能体是否存在且已发布
        agent = self.get_published_agent(agent_id)

        # 加载用户配置
        agent_config = self._load_agent_config(agent)

        # 生成系统运行时配置
        runtime_config = RuntimeConfig.get_runtime_config(agent_config)

        # 初始化智能体（占位实现）
        # deep_agent = self._initialize_agent_from_config(agent_config, runtime_config)

        # TODO: 实现实际的智能体运行逻辑
        # result = deep_agent.run(input_data)
        # 这里返回一个占位响应
        return {
            "status": "success",
            "message": f"Agent {agent.name} executed successfully",
            "input": input_data,
            "output": {"result": "Placeholder output"},
            "config_loaded": True,
            "runtime_config": runtime_config,
        }

    async def chat_agent_stream(
        self, agent_id: int, message: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """与智能体聊天（流式响应）"""
        # 验证智能体是否存在且已发布
        agent = self.get_published_agent(agent_id)

        # 加载用户配置
        agent_config = self._load_agent_config(agent)

        # 生成系统运行时配置
        runtime_config = RuntimeConfig.get_runtime_config(agent_config)

        # TODO: 实现实际的智能体聊天逻辑
        # 这里返回一个占位流式响应，模拟 AI 回复
        response_text = f"这是来自智能体 {agent.name} 的回复：{message}"
        words = response_text.split()

        for i, word in enumerate(words, start=1):
            # 模拟流式输出，每个词作为一个块
            chunk = {
                "id": i,
                "data": word + (" " if i < len(words) else ""),
            }
            yield chunk
            # 模拟网络延迟
            await asyncio.sleep(0.1)

