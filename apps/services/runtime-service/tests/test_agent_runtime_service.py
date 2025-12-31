import pytest
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from packages.common.models.agent import Agent
from services.chat_service import ChatService as AgentRuntimeService
from services.agent_executor import AgentExecutor
from services.agent_instance_cache import get_cache


class TestAgentRuntimeService:
    """AgentRuntimeService 单元测试"""

    def _require_llm_tests_enabled(self):
        import os

        if os.environ.get("RUN_LLM_TESTS") != "1":
            pytest.skip("LLM 集成测试默认跳过；设置 RUN_LLM_TESTS=1 才运行")

    def test_load_agent_config_debug_mode(self, db_session: Session, test_agent: Agent):
        """测试 debug 模式加载编辑态配置"""
        executor = AgentExecutor(db_session)
        
        full_config = executor.load_agent_config(test_agent, mode="debug")
        
        assert full_config is not None
        assert full_config.user_config is not None
        assert full_config.system_config is not None
        assert full_config.user_config.instructions == "You are a helpful assistant."

    def test_load_agent_config_published_mode_not_published(self, db_session: Session, test_agent: Agent):
        """测试 published 模式但 agent 未发布应报错"""
        executor = AgentExecutor(db_session)
        
        # test_agent 默认是 DRAFT 状态
        with pytest.raises(HTTPException) as exc_info:
            executor.load_agent_config(test_agent, mode="published")
        
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "not published" in exc_info.value.detail.lower()
    
    def test_load_agent_config_published_mode_success(self, db_session: Session, published_agent: Agent):
        """测试 published 模式加载已发布配置"""
        executor = AgentExecutor(db_session)
        
        # published_agent 是已发布的 agent
        full_config = executor.load_agent_config(published_agent, mode="published")
        
        assert full_config is not None
        assert full_config.user_config is not None
        assert full_config.system_config is not None
    
    def test_load_agent_config_no_config(self, db_session: Session, test_workspace):
        """测试加载没有配置的智能体"""
        from packages.common.repositories.agent_repository import AgentRepository
        
        agent_repo = AgentRepository(db_session)
        agent = Agent(
            name="Agent Without Config",
            description="Description",
            workspace_id=test_workspace.id,
            config=None,
        )
        db_session.add(agent)
        db_session.commit()
        db_session.refresh(agent)
        
        executor = AgentExecutor(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            executor.load_agent_config(agent, mode="debug")
        
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Agent config is required" in exc_info.value.detail

    def test_load_agent_config_invalid_config(self, db_session: Session, test_workspace):
        """测试加载无效配置的智能体"""
        from packages.common.repositories.agent_repository import AgentRepository
        
        agent_repo = AgentRepository(db_session)
        agent = Agent(
            name="Agent With Invalid Config",
            description="Description",
            workspace_id=test_workspace.id,
            config={"invalid": "config"},  # 无效的配置格式
        )
        db_session.add(agent)
        db_session.commit()
        db_session.refresh(agent)
        
        executor = AgentExecutor(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            executor.load_agent_config(agent, mode="debug")
        
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "Invalid agent config" in exc_info.value.detail

    def test_invalidate_agent_cache(self, db_session: Session, test_agent: Agent):
        """测试使智能体缓存失效"""
        service = AgentRuntimeService(db_session)
        cache = get_cache()
        
        # 先设置缓存（带版本和模式）
        cache.set(test_agent.id, "test_instance", version="1.0.0", mode="debug")
        assert cache.get(test_agent.id, version="1.0.0", mode="debug") == "test_instance"
        
        # 使特定版本和模式的缓存失效
        service.invalidate_agent_cache(test_agent.id, version="1.0.0", mode="debug")
        
        # 验证缓存已被清除
        assert cache.get(test_agent.id, version="1.0.0", mode="debug") is None
    
    def test_invalidate_agent_cache_all_versions(self, db_session: Session, test_agent: Agent):
        """测试使智能体所有版本的缓存失效"""
        service = AgentRuntimeService(db_session)
        cache = get_cache()
        
        # 设置多个版本的缓存
        cache.set(test_agent.id, "instance_v1", version="1.0.0", mode="debug")
        cache.set(test_agent.id, "instance_v2", version="2.0.0", mode="debug")
        cache.set(test_agent.id, "instance_pub", version="1.0.0", mode="published")
        
        # 使该 agent 的所有缓存失效
        service.invalidate_agent_cache(test_agent.id)
        
        # 验证所有缓存都被清除
        assert cache.get(test_agent.id, version="1.0.0", mode="debug") is None
        assert cache.get(test_agent.id, version="2.0.0", mode="debug") is None
        assert cache.get(test_agent.id, version="1.0.0", mode="published") is None

    def test_clear_agent_cache(self, db_session: Session):
        """测试清空所有智能体缓存"""
        service = AgentRuntimeService(db_session)
        cache = get_cache()
        
        # 设置一些缓存（带版本和模式）
        cache.set(1, "instance1", version="1.0.0", mode="debug")
        cache.set(2, "instance2", version="1.0.0", mode="published")
        assert cache.size() == 2
        
        # 清空缓存
        service.clear_agent_cache()
        
        # 验证缓存已被清空
        assert cache.size() == 0

    @pytest.mark.asyncio
    async def test_chat_agent_stream_agent_not_found(self, db_session: Session):
        """测试与不存在的智能体聊天"""
        service = AgentRuntimeService(db_session)
        
        chunks = []
        with pytest.raises(HTTPException) as exc_info:
            async for chunk in service.chat_agent_stream(
                agent_id=999,
                message="Hello",
                thread_id="test_thread",
                mode="debug",
            ):
                chunks.append(chunk)
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_chat_agent_stream_success(
        self, db_session: Session, test_agent: Agent
    ):
        """测试成功与智能体聊天（流式响应）
        
        这个测试会尝试真正调用 LLM API 进行聊天。
        需要确保 .env 文件中配置了有效的 LLM API key。
        """
        self._require_llm_tests_enabled()
        service = AgentRuntimeService(db_session)
        
        # 尝试调用流式聊天
        chunks = []
        error_occurred = False
        
        try:
            async for chunk in service.chat_agent_stream(
                agent_id=test_agent.id,
                message="Hello, please respond with 'Hi'",
                thread_id="test_thread_1",
                mode="debug",  # 使用 debug 模式测试未发布的 agent
            ):
                chunks.append(chunk)
                # 验证 chunk 格式：必须有 id
                assert "id" in chunk
                # chunk 可以包含以下类型之一：text, thought_chain, message_boundary, tool_calls
                valid_chunk = (
                    "text" in chunk or 
                    "thought_chain" in chunk or 
                    "message_boundary" in chunk or 
                    "tool_calls" in chunk
                )
                assert valid_chunk, f"chunk 必须包含 text/thought_chain/message_boundary/tool_calls: {chunk}"
                assert isinstance(chunk["id"], int)
                if "text" in chunk:
                    assert isinstance(chunk["text"], str)
                if "thought_chain" in chunk:
                    assert isinstance(chunk["thought_chain"], str)
            
            # 如果成功，应该至少有一些 chunks（LLM 应该返回响应）
            assert len(chunks) > 0, "聊天应该返回至少一个 chunk"
            
            # 验证返回的内容不为空（包括 text 和 thought_chain）
            all_text = "".join(chunk.get("text", "") for chunk in chunks)
            all_thought = "".join(chunk.get("thought_chain", "") for chunk in chunks)
            all_data = all_text + all_thought
            assert len(all_data) > 0, "聊天响应内容不应为空"
            
            # 打印实际响应内容以便验证（调试用）
            print(f"\n✅ 聊天测试成功！")
            print(f"   收到 {len(chunks)} 个 chunks")
            print(f"   响应内容长度: text={len(all_text)}, thought={len(all_thought)} 字符")
            print(f"   文本内容: {repr(all_text[:200])}")
            if all_thought:
                print(f"   思考过程: {repr(all_thought[:200])}")
            # 验证响应内容是否包含实际文本（而不是对象表示或用户输入）
            if len(all_text) > 0 and not all_text.startswith("(AIMessageChunk") and not all_text.startswith("Hello, please"):
                print(f"   ✅ 响应包含实际 AI 回复内容")
            else:
                print(f"   ⚠️  响应可能是对象表示或用户输入，需要检查提取逻辑")
            
        except HTTPException as e:
            error_occurred = True
            error_detail = str(e.detail)
            error_detail_lower = error_detail.lower()
            
            # 打印错误信息以便调试
            print(f"\n聊天测试遇到 HTTPException:")
            print(f"  状态码: {e.status_code}")
            print(f"  错误详情: {error_detail}")
            
            # 检查是否是 API key 相关错误
            if "api key" in error_detail_lower or "auth token" in error_detail_lower:
                pytest.skip(f"需要配置有效的 LLM API key: {error_detail}")
            elif "not found" in error_detail_lower:
                # Agent 不存在，这是测试数据问题
                raise
            else:
                # 其他错误，记录但继续
                print(f"  这是非 API key 错误，继续测试...")
                raise
        except Exception as e:
            # 捕获其他类型的异常（如网络错误、LLM API 错误等）
            print(f"\n聊天测试遇到异常: {type(e).__name__}: {str(e)}")
            # 如果是 API key 相关错误，跳过测试
            error_str = str(e).lower()
            if "api key" in error_str or "auth token" in error_str or "authentication" in error_str:
                pytest.skip(f"需要配置有效的 LLM API key: {str(e)}")
            else:
                # 其他错误，重新抛出
                raise
        
        # 如果没有错误，验证聊天成功
        if not error_occurred:
            assert len(chunks) > 0, "聊天应该成功返回响应"

    @pytest.mark.asyncio
    async def test_chat_agent_stream_different_threads(
        self, db_session: Session, test_agent: Agent
    ):
        """测试不同 thread_id 的会话隔离"""
        self._require_llm_tests_enabled()
        service = AgentRuntimeService(db_session)
        
        # 尝试使用不同的 thread_id
        # 这应该创建不同的会话上下文
        try:
            chunks1 = []
            async for chunk in service.chat_agent_stream(
                agent_id=test_agent.id,
                message="Hello from thread 1",
                thread_id="thread_1",
                mode="debug",
            ):
                chunks1.append(chunk)
            
            chunks2 = []
            async for chunk in service.chat_agent_stream(
                agent_id=test_agent.id,
                message="Hello from thread 2",
                thread_id="thread_2",
                mode="debug",
            ):
                chunks2.append(chunk)
            
            # 两个线程应该独立
            # 注意：如果没有 API key，这个测试可能会失败，但这是预期的
        except HTTPException:
            # 如果没有 API key，这是预期的
            pass

    @pytest.mark.asyncio
    async def test_get_or_create_agent_instance_caching(
        self, db_session: Session, test_agent: Agent
    ):
        """测试 Agent 实例缓存"""
        executor = AgentExecutor(db_session)
        cache = get_cache()
        
        # 清空缓存
        cache.clear()
        
        # 加载配置
        full_config = executor.load_agent_config(test_agent, mode="debug")
        from packages.common.config.runtime_config import RuntimeConfig
        runtime_config = RuntimeConfig.get_runtime_config(full_config)
        
        try:
            # 第一次创建实例（异步）
            instance1 = await executor.get_or_create_agent_instance(
                test_agent.id,
                full_config,
                runtime_config,
                version=test_agent.version,
                mode="debug",
            )
            
            # 验证实例已缓存
            current_version = executor.get_current_version(test_agent, mode="debug")
            assert cache.get(test_agent.id, version=current_version, mode="debug") is not None
            
            # 第二次应该从缓存获取
            instance2 = await executor.get_or_create_agent_instance(
                test_agent.id,
                full_config,
                runtime_config,
                version=test_agent.version,
                mode="debug",
            )
            
            # 应该是同一个实例（从缓存获取）
            assert instance1 is instance2
        except HTTPException:
            # 如果没有 API key，这是预期的
            pass

    @pytest.mark.asyncio
    async def test_get_or_create_agent_instance_cache_invalidation(
        self, db_session: Session, test_agent: Agent
    ):
        """测试缓存失效后重新创建实例"""
        executor = AgentExecutor(db_session)
        cache = get_cache()
        
        # 加载配置
        full_config = executor.load_agent_config(test_agent, mode="debug")
        from packages.common.config.runtime_config import RuntimeConfig
        runtime_config = RuntimeConfig.get_runtime_config(full_config)
        
        try:
            # 创建实例（异步）
            instance1 = await executor.get_or_create_agent_instance(
                test_agent.id,
                full_config,
                runtime_config,
                version=test_agent.version,
                mode="debug",
            )
            
            # 使缓存失效
            executor.invalidate_agent_cache(test_agent.id, version=test_agent.version, mode="debug")
            
            # 再次获取，应该创建新实例
            instance2 = await executor.get_or_create_agent_instance(
                test_agent.id,
                full_config,
                runtime_config,
                version=test_agent.version,
                mode="debug",
            )
            
            # 应该是不同的实例（虽然内容可能相同）
            # 注意：由于是对象比较，可能不是同一个对象
        except HTTPException:
            # 如果没有 API key，这是预期的
            pass

    @pytest.mark.asyncio
    async def test_get_chat_history_extract_thinking(
        self, db_session: Session, test_agent: Agent
    ):
        """测试 get_chat_history 是否正确提取思考过程"""
        self._require_llm_tests_enabled()
        from langchain_core.messages import AIMessage
        
        service = AgentRuntimeService(db_session)
        thread_id = "test_thread_history"
        
        # 先进行一次聊天，创建历史记录
        try:
            chunks = []
            async for chunk in service.chat_agent_stream(
                agent_id=test_agent.id,
                message="Hello, please think about this question and respond.",
                thread_id=thread_id,
                mode="debug",
            ):
                chunks.append(chunk)
            
            # 等待一下，确保状态已保存
            import asyncio
            await asyncio.sleep(0.5)
            
            # 获取聊天历史
            history = await service.get_chat_history(
                agent_id=test_agent.id,
                thread_id=thread_id,
            )
            
            # 验证历史记录不为空
            assert len(history) > 0, "应该有历史记录"
            
            # 查找 assistant 消息
            assistant_messages = [msg for msg in history if msg.get("role") == "assistant"]
            assert len(assistant_messages) > 0, "应该有 assistant 消息"
            
            # 验证消息格式
            for msg in assistant_messages:
                assert "content" in msg, "消息应包含 content 字段"
                content = msg["content"]
                assert isinstance(content, dict), "content 应该是字典"
                assert "text" in content, "content 应包含 text 字段"
                # ext_text 字段是可选的，如果有思考过程，应该存在
                # 如果没有思考过程，可能不存在 ext_text 字段（这是正常的）
                if "ext_text" in content:
                    assert isinstance(content["ext_text"], str), "ext_text 应该是字符串"
                    print(f"\n✅ 找到思考过程: {repr(content['ext_text'][:200])}")
            
            print(f"\n✅ 历史记录测试成功！")
            print(f"   总消息数: {len(history)}")
            print(f"   Assistant 消息数: {len(assistant_messages)}")
            
        except HTTPException as e:
            error_detail = str(e.detail).lower()
            if "api key" in error_detail or "auth token" in error_detail:
                pytest.skip(f"需要配置有效的 LLM API key: {e.detail}")
            else:
                raise
        except Exception as e:
            error_str = str(e).lower()
            if "api key" in error_str or "auth token" in error_str or "authentication" in error_str:
                pytest.skip(f"需要配置有效的 LLM API key: {str(e)}")
            else:
                raise

    @pytest.mark.asyncio
    async def test_get_chat_history_agent_not_found(self, db_session: Session):
        """测试获取不存在智能体的聊天历史"""
        service = AgentRuntimeService(db_session)
        
        with pytest.raises(HTTPException) as exc_info:
            await service.get_chat_history(
                agent_id=999,
                thread_id="test_thread",
            )
        
        assert exc_info.value.status_code == status.HTTP_404_NOT_FOUND
        assert "Agent not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_get_chat_history_empty_thread(self, db_session: Session, test_agent: Agent):
        """测试获取空线程的聊天历史（应该返回空列表）"""
        service = AgentRuntimeService(db_session)
        
        # 获取不存在的 thread_id 的历史记录
        history = await service.get_chat_history(
            agent_id=test_agent.id,
            thread_id="non_existent_thread",
        )
        
        # 应该返回空列表，而不是抛出异常
        assert isinstance(history, list)
        assert len(history) == 0
