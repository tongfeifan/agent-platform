"""聊天服务模块

职责：
- 协调各模块完成聊天流程
- 简化的 chat_agent_stream 方法
- get_chat_history 方法
- 消息持久化逻辑
"""

import logging
from typing import Any, AsyncGenerator

from langchain_core.messages import HumanMessage
from sqlalchemy.orm import Session

from packages.common.repositories.chat_message_repository import ChatMessageRepository

from services.agent_executor import AgentExecutor
from services.message_formatter import format_assistant_content
from services.proxy_utils import clear_all_proxies
from services.stream_processor import StreamEventProcessor
from services.stream_state import StreamState

logger = logging.getLogger(__name__)


class ChatService:
    """聊天服务
    
    负责协调 Agent 执行器、流处理器等模块完成聊天流程。
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.agent_executor = AgentExecutor(db)
        self.chat_message_repo = ChatMessageRepository(db)
        self.stream_processor = StreamEventProcessor()
        # 向后兼容：提供 repository 属性
        self.repository = self.agent_executor.repository
    
    async def chat_agent_stream(
        self,
        agent_id: int,
        message: str,
        thread_id: str,
        mode: str = "published",
        user_id: str | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """与智能体聊天（流式响应）
        
        Args:
            agent_id: 智能体 ID
            message: 用户消息
            thread_id: 会话 ID
            mode: 运行模式 - "published" 使用已发布版本配置，"debug" 使用编辑态配置
            
        Yields:
            流式响应 chunk
        """
        # 1. 获取 Agent 实体
        agent = self.agent_executor.get_agent(agent_id)
        
        if not user_id:
            raise ValueError("user_id is required for chat")

        # 2. 保存用户消息到数据库
        self.chat_message_repo.create_user_message(agent_id, user_id, thread_id, message, mode=mode)
        
        # 3. 加载完整配置
        full_config = self.agent_executor.load_agent_config(agent, mode=mode)

        # 4. 获取或创建 Agent 实例（异步，因为需要创建异步 checkpointer）
        agent_instance = await self.agent_executor.get_or_create_agent_instance(
            agent_id=agent_id,
            full_config=full_config,
            version=agent.version,
            mode=mode,
        )
        
        # 5. 初始化流状态
        state = StreamState()
        
        # 6. 执行流式对话
        config = {"configurable": {"thread_id": thread_id}}
        input_data = {"messages": [HumanMessage(content=message)]}
        
        try:
            async for stream_mode, stream_data in agent_instance.astream(
                input_data, config=config, stream_mode=["updates", "messages"]
            ):
                logger.debug(
                    f"Stream event: mode={stream_mode}, type={type(stream_data).__name__}"
                )
                
                async for chunk in self.stream_processor.process_event(
                    stream_mode, stream_data, state
                ):
                    yield chunk
                    
        except Exception as e:
            # Keep full traceback for debugging
            logger.exception(
                "Error in chat_agent_stream for agent_id=%s",
                agent_id,
            )
            try:
                import sentry_sdk

                sentry_sdk.capture_exception(e)
            except Exception:
                pass
            error_msg = str(e) or repr(e)
            
            # 检查是否是代理配置错误
            if any(keyword in error_msg.lower() for keyword in ["proxy", "port", "invalid"]):
                clear_all_proxies()
            
            # IMPORTANT:
            # This function is used as StreamingResponse body iterator. Once StreamingResponse is returned,
            # response headers (200) are already sent, so raising HTTPException here can cause:
            # "Caught handled exception, but response already started."
            yield {
                "id": state.chunk_id + 1,
                "error": {"type": "InternalServerError", "message": "Internal Server Error"},
                "text": "\n[Error: Internal Server Error]",
            }
            return
        finally:
            # 7. 流式响应结束时，保存 AI 回复到数据库
            if state.has_yielded:
                try:
                    execution_steps = state.get_ordered_execution_steps()
                    content = format_assistant_content(
                        text=state.accumulated_text,
                        execution_steps=execution_steps,
                    )
                    self.chat_message_repo.create_assistant_message(
                        agent_id=agent_id,
                        user_id=user_id,
                        thread_id=thread_id,
                        content=content,
                        mode=mode,
                    )
                    logger.debug(
                        f"Saved assistant message for agent_id={agent_id}, "
                        f"thread_id={thread_id}"
                    )
                except Exception as save_error:
                    logger.error(f"Failed to save assistant message: {save_error}")
    
    async def get_chat_history(
        self,
        agent_id: int,
        user_id: str,
        thread_id: str,
        mode: str = "debug",
    ) -> list[dict[str, Any]]:
        """获取聊天历史（从数据库查询）
        
        Args:
            agent_id: Agent ID
            thread_id: 会话 ID
            mode: 运行模式 ("debug" 或 "published")
            
        Returns:
            聊天历史列表
        """
        # 验证智能体是否存在
        self.agent_executor.get_agent(agent_id)
        
        # 从数据库查询指定模式的聊天记录
        messages = self.chat_message_repo.get_by_thread_id(agent_id, user_id, thread_id, mode=mode)

        # 兼容历史数据：如果历史消息/线程曾以 user_id=NULL 写入（早期版本或异常场景），则允许当前用户“认领”。
        if not messages:
            claimed_threads = self.chat_message_repo.thread_repo.claim_unowned_thread(
                agent_id=agent_id,
                user_id=user_id,
                thread_id=thread_id,
                mode=mode,
            )
            claimed_messages = self.chat_message_repo.claim_unowned_messages(
                agent_id=agent_id,
                user_id=user_id,
                thread_id=thread_id,
                mode=mode,
            )
            if claimed_threads or claimed_messages:
                messages = self.chat_message_repo.get_by_thread_id(
                    agent_id, user_id, thread_id, mode=mode
                )
        
        # 转换为前端格式
        return [
            {
                "role": msg.role,
                "content": msg.content,
            }
            for msg in messages
        ]
    
    def invalidate_agent_cache(
        self,
        agent_id: int,
        version: str | None = None,
        mode: str | None = None,
    ) -> None:
        """使特定智能体的缓存失效
        
        委托给 AgentExecutor 处理
        """
        self.agent_executor.invalidate_agent_cache(agent_id, version, mode)
    
    def clear_agent_cache(self) -> None:
        """清空所有缓存
        
        委托给 AgentExecutor 处理
        """
        self.agent_executor.clear_agent_cache()


# 保持向后兼容的别名
AgentRuntimeService = ChatService
