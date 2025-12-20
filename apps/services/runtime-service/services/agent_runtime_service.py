import asyncio
import logging
from typing import TYPE_CHECKING, Any, AsyncGenerator, Dict

from fastapi import HTTPException, status
from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph

from packages.common.config.config_manager import deserialize_full_config
from packages.common.config.runtime_config import RuntimeConfig
from packages.common.models.agent import Agent
from packages.common.repositories.agent_repository import AgentRepository
from packages.common.schemas.agent_config import FullAgentConfig

from services.agent_instance_cache import get_cache
from services.deepagents_adapter import (
    create_checkpointer,
    create_deep_agent_from_config,
)
from services.utils import clear_all_proxies

logger = logging.getLogger(__name__)


def _extract_content_from_event(event: Any) -> str:
    """从事件中提取文本内容"""
    # 如果是消息对象（如 AIMessageChunk），直接提取内容
    if hasattr(event, "content"):
        content = event.content
        # content 可能是字符串、列表或其他类型
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            # 如果是列表，提取所有文本内容
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and "text" in item:
                    text_parts.append(item["text"])
            return "".join(text_parts) if text_parts else ""
        elif content:
            return str(content)
    
    # 如果是字典格式
    if isinstance(event, dict):
        if "messages" in event:
            # 提取最后一条消息的内容
            for msg in reversed(event["messages"]):
                if hasattr(msg, "content") and msg.content:
                    content = msg.content
                    if isinstance(content, str):
                        return content
                    elif isinstance(content, list):
                        text_parts = [str(item) for item in content if item]
                        return "".join(text_parts) if text_parts else ""
                    return str(content)
        elif "content" in event:
            return str(event["content"])
    
    # 最后尝试转换为字符串
    return str(event)


async def _stream_content_as_chunks(content: str, start_id: int = 0, key: str = "text") -> AsyncGenerator[Dict[str, Any], None]:
    """将内容按字符流式输出"""
    chunk_id = start_id
    for char in content:
        chunk_id += 1
        yield {"id": chunk_id, key: char}


class AgentRuntimeService:
    """智能体运行服务"""

    def __init__(self, db: Session):
        self.repository = AgentRepository(db)

    def _load_agent_config(self, agent: Agent) -> FullAgentConfig:
        """加载智能体完整配置（包含用户配置和系统配置）"""
        if agent.config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Agent config is required for running",
            )
        full_config = deserialize_full_config(agent.config)
        if full_config is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid agent config",
            )
        return full_config

    def _get_or_create_agent_instance(
        self, agent_id: int, full_config: FullAgentConfig, runtime_config: Dict[str, Any]
    ) -> "CompiledStateGraph[Any, Any, Any, Any]":
        """获取或创建 Agent 实例（带缓存）"""
        cache = get_cache()
        
        # 尝试从缓存获取
        cached_instance = cache.get(agent_id)
        if cached_instance is not None:
            logger.debug(f"Using cached agent instance for agent_id={agent_id}")
            return cached_instance
        
        # 缓存未命中，创建新实例
        logger.info(f"Creating new agent instance for agent_id={agent_id}")
        try:
            # 创建 checkpointer
            checkpointer = create_checkpointer()
            
            # 创建 Agent 实例
            agent_instance = create_deep_agent_from_config(
                full_config=full_config,
                runtime_config=runtime_config,
                checkpointer=checkpointer,
            )
            
            # 存入缓存
            cache.set(agent_id, agent_instance)
            
            return agent_instance
        except Exception as e:
            logger.error(f"Failed to create agent instance for agent_id={agent_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize agent: {str(e)}",
            )

    def invalidate_agent_cache(self, agent_id: int) -> None:
        """使特定智能体的缓存失效"""
        cache = get_cache()
        cache.invalidate(agent_id)
        logger.info(f"Invalidated cache for agent_id={agent_id}")

    def clear_agent_cache(self) -> None:
        """清空所有缓存"""
        cache = get_cache()
        cache.clear()
        logger.info("Cleared all agent cache")

    async def chat_agent_stream(
        self, agent_id: int, message: str, thread_id: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """与智能体聊天（流式响应）"""
        # 验证智能体是否存在（不检查发布状态，允许调试未发布的智能体）
        agent = self.repository.get(agent_id)
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )

        # 加载完整配置（包含用户配置和系统配置）
        full_config = self._load_agent_config(agent)

        # 生成系统运行时配置
        runtime_config = RuntimeConfig.get_runtime_config(full_config)

        # 获取或创建 Agent 实例
        agent_instance = self._get_or_create_agent_instance(
            agent_id=agent_id,
            full_config=full_config,
            runtime_config=runtime_config,
        )

        config = {"configurable": {"thread_id": thread_id}}
        input_data = {"messages": [HumanMessage(content=message)]}
        chunk_id = 0
        has_yielded = False

        try:
            # create_deep_agent 返回的 StateGraph 总是有 astream 方法
            # 使用多模式组合：updates 用于提取思考过程，messages 用于提取消息内容
            from langchain_core.messages import AIMessage, AIMessageChunk

            async for stream_mode, stream_data in agent_instance.astream(
                input_data, config=config, stream_mode=["updates", "messages"]
            ):
                logger.debug(f"Stream event: mode={stream_mode}, type={type(stream_data).__name__}")
                
                if stream_mode == "messages":
                    # 处理消息内容，流式输出 text 字段
                    # stream_mode="messages" 返回的是 (message, metadata) 元组
                    if isinstance(stream_data, tuple):
                        msg = stream_data[0]
                        msg_metadata = stream_data[1] if len(stream_data) > 1 else None
                    else:
                        msg = stream_data
                        msg_metadata = None
                    
                    # 处理 AI 消息（包括流式块和完整消息）
                    if isinstance(msg, (AIMessageChunk, AIMessage)):
                        content = msg.content
                        if isinstance(content, str) and content:
                            # 流式输出文本内容
                            async for text_chunk in _stream_content_as_chunks(content, chunk_id, "text"):
                                chunk_id = text_chunk["id"]
                                has_yielded = True
                                yield text_chunk
                        elif isinstance(content, list):
                            # content 是列表格式，可能包含多种类型：
                            # - {'type': 'thinking', 'thinking': '...', 'index': 0} - 思考过程
                            # - {'type': 'text', 'text': '...', 'index': 1} - 最终回答
                            for item in content:
                                if isinstance(item, str) and item:
                                    async for text_chunk in _stream_content_as_chunks(item, chunk_id, "text"):
                                        chunk_id = text_chunk["id"]
                                        has_yielded = True
                                        yield text_chunk
                                elif isinstance(item, dict):
                                    item_type = item.get("type", "")
                                    
                                    # 处理思考过程 (type: thinking)
                                    if item_type == "thinking" and "thinking" in item:
                                        thinking_text = item["thinking"]
                                        if isinstance(thinking_text, str) and thinking_text:
                                            async for thought_chunk in _stream_content_as_chunks(
                                                thinking_text, chunk_id, "thought_chain"
                                            ):
                                                chunk_id = thought_chunk["id"]
                                                has_yielded = True
                                                yield thought_chunk
                                    
                                    # 处理文本内容 (type: text 或没有 type 但有 text)
                                    elif "text" in item:
                                        text = item["text"]
                                        if isinstance(text, str) and text:
                                            async for text_chunk in _stream_content_as_chunks(text, chunk_id, "text"):
                                                chunk_id = text_chunk["id"]
                                                has_yielded = True
                                                yield text_chunk
                        
                        # 检查消息的 response_metadata 中是否有思考过程
                        if hasattr(msg, "response_metadata") and msg.response_metadata:
                            metadata_dict = msg.response_metadata
                            if isinstance(metadata_dict, dict):
                                # 检查常见的思考过程字段
                                thought_text = (
                                    metadata_dict.get("thinking") or
                                    metadata_dict.get("reasoning") or
                                    metadata_dict.get("thought_chain") or
                                    metadata_dict.get("extended_thinking")
                                )
                                if thought_text:
                                    thought_str = str(thought_text)
                                    if thought_str:
                                        async for thought_chunk in _stream_content_as_chunks(
                                            thought_str, chunk_id, "thought_chain"
                                        ):
                                            chunk_id = thought_chunk["id"]
                                            has_yielded = True
                                            yield thought_chunk
                        
                        # 检查消息的 additional_kwargs 中是否有思考过程
                        if hasattr(msg, "additional_kwargs") and msg.additional_kwargs:
                            additional = msg.additional_kwargs
                            if isinstance(additional, dict):
                                thought_text = (
                                    additional.get("thinking") or
                                    additional.get("reasoning") or
                                    additional.get("thought_chain")
                                )
                                if thought_text:
                                    thought_str = str(thought_text)
                                    if thought_str:
                                        async for thought_chunk in _stream_content_as_chunks(
                                            thought_str, chunk_id, "thought_chain"
                                        ):
                                            chunk_id = thought_chunk["id"]
                                            has_yielded = True
                                            yield thought_chunk
                
                elif stream_mode == "updates":
                    # 处理节点更新，提取思考过程
                    # stream_mode="updates" 返回的是 {node_name: {messages: [...], ...}} 格式
                    if isinstance(stream_data, dict):
                        for node_name, node_data in stream_data.items():
                            if isinstance(node_data, dict):
                                # 检查节点数据中是否有思考过程字段
                                thought_text = None
                                for key in ["thinking", "reasoning", "thought_chain", "intermediate_steps"]:
                                    if key in node_data:
                                        value = node_data[key]
                                        if value:
                                            thought_text = str(value)
                                            break
                                
                                if thought_text:
                                    # 流式输出思考过程
                                    async for thought_chunk in _stream_content_as_chunks(
                                        thought_text, chunk_id, "thought_chain"
                                    ):
                                        chunk_id = thought_chunk["id"]
                                        has_yielded = True
                                        yield thought_chunk
        except Exception as e:
            logger.error(f"Error in chat_agent_stream for agent_id={agent_id}: {e}")
            error_msg = str(e)
            
            # 检查是否是代理配置错误
            if "proxy" in error_msg.lower() or "port" in error_msg.lower() or "invalid" in error_msg.lower():
                # 尝试清理代理配置并记录警告
                clear_all_proxies()
            
            # 如果已经 yield 过数据，只能 yield 错误消息，不能 raise HTTPException
            if has_yielded:
                yield {"id": chunk_id + 1, "text": f"\n[Error: {error_msg}]"}
                return
            else:
                # 如果还没有 yield 任何数据，可以 raise HTTPException
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Agent execution error: {error_msg}",
                )

    async def get_chat_history(
        self, agent_id: int, thread_id: str
    ) -> list[Dict[str, Any]]:
        """获取聊天历史"""
        # 验证智能体是否存在
        agent = self.repository.get(agent_id)
        if not agent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found",
            )

        # 加载完整配置（包含用户配置和系统配置）
        full_config = self._load_agent_config(agent)

        # 生成系统运行时配置
        runtime_config = RuntimeConfig.get_runtime_config(full_config)

        # 获取或创建 Agent 实例
        agent_instance = self._get_or_create_agent_instance(
            agent_id=agent_id,
            full_config=full_config,
            runtime_config=runtime_config,
        )

        config = {"configurable": {"thread_id": thread_id}}

        try:
            # 通过 aget_state 获取状态，状态中包含 messages
            state = await agent_instance.aget_state(config)
            
            if not state or not state.values:
                return []
            
            messages = state.values.get("messages", [])
            if not messages:
                return []
            
            # 转换消息格式为前端需要的格式
            from langchain_core.messages import HumanMessage, AIMessage
            
            history: list[Dict[str, Any]] = []
            for msg in messages:
                if isinstance(msg, HumanMessage):
                    content = msg.content
                    if isinstance(content, str):
                        history.append({
                            "role": "user",
                            "content": {"text": content},
                        })
                    elif isinstance(content, list):
                        # 处理多模态内容
                        text_parts = []
                        for item in content:
                            if isinstance(item, str):
                                text_parts.append(item)
                            elif isinstance(item, dict) and "text" in item:
                                text_parts.append(item["text"])
                        history.append({
                            "role": "user",
                            "content": {"text": "".join(text_parts) if text_parts else ""},
                        })
                elif isinstance(msg, AIMessage):
                    content = msg.content
                    if isinstance(content, str):
                        history.append({
                            "role": "assistant",
                            "content": {"text": content},
                        })
                    elif isinstance(content, list):
                        # 处理多模态内容
                        text_parts = []
                        for item in content:
                            if isinstance(item, str):
                                text_parts.append(item)
                            elif isinstance(item, dict) and "text" in item:
                                text_parts.append(item["text"])
                        history.append({
                            "role": "assistant",
                            "content": {"text": "".join(text_parts) if text_parts else ""},
                        })
            
            return history
        except Exception as e:
            logger.error(f"Error in get_chat_history for agent_id={agent_id}, thread_id={thread_id}: {e}")
            # 如果获取状态失败（例如 thread_id 不存在），返回空列表而不是抛出异常
            return []

