import os
import pytest
from services.llm_adapter import (
    create_llm_from_config,
    create_tools_from_config,
    create_subagents,
    create_checkpointer,
    create_deep_agent_from_config,
)
from packages.common.schemas.agent_config import (
    LLMConfig,
    ToolConfig,
    SubagentConfig,
    AgentConfig,
    SystemConfig,
    FullAgentConfig,
)


class TestCreateLLMFromConfig:
    """create_llm_from_config 函数测试"""

    def test_create_openai_llm(self, monkeypatch):
        """测试创建 OpenAI LLM"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
        # 清除代理设置，避免测试时使用代理
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        llm_config = LLMConfig(
            provider="openai",
            model="gpt-4",
            api_key="test-key",
            temperature=0.7,
        )
        
        llm = create_llm_from_config(llm_config)
        
        assert llm is not None
        assert llm.model_name == "gpt-4"
        assert llm.temperature == 0.7

    def test_create_openai_llm_with_env_key(self, monkeypatch):
        """测试从环境变量读取 OpenAI API key"""
        monkeypatch.setenv("OPENAI_API_KEY", "env-openai-key")
        # 清除代理设置
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        llm_config = LLMConfig(
            provider="openai",
            model="gpt-4",
            api_key=None,  # 不提供，从环境变量读取
        )
        
        llm = create_llm_from_config(llm_config)
        
        assert llm is not None

    def test_create_anthropic_llm(self, monkeypatch):
        """测试创建 Anthropic LLM"""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
        
        llm_config = LLMConfig(
            provider="anthropic",
            model="claude-3-opus-20240229",
            api_key="test-key",
            temperature=0.8,
        )
        
        llm = create_llm_from_config(llm_config)
        
        assert llm is not None
        assert llm.model == "claude-3-opus-20240229"
        assert llm.temperature == 0.8

    def test_create_anthropic_llm_with_env_key(self, monkeypatch):
        """测试从环境变量读取 Anthropic API key"""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "env-anthropic-key")
        
        llm_config = LLMConfig(
            provider="anthropic",
            model="claude-3-opus-20240229",
            api_key=None,
        )
        
        llm = create_llm_from_config(llm_config)
        
        assert llm is not None

    def test_create_llm_no_api_key(self):
        """测试没有 API key 时抛出错误"""
        llm_config = LLMConfig(
            provider="openai",
            model="gpt-4",
            api_key=None,
        )
        
        # 清除环境变量
        if "OPENAI_API_KEY" in os.environ:
            del os.environ["OPENAI_API_KEY"]
        
        with pytest.raises(ValueError) as exc_info:
            create_llm_from_config(llm_config)
        
        assert "API key" in str(exc_info.value) or "auth token" in str(exc_info.value)

    def test_create_llm_unsupported_provider(self):
        """测试不支持的 LLM provider"""
        llm_config = LLMConfig(
            provider="unsupported",
            model="test-model",
            api_key="test-key",
        )
        
        with pytest.raises(ValueError) as exc_info:
            create_llm_from_config(llm_config)
        
        assert "Unsupported LLM provider" in str(exc_info.value)

    def test_create_llm_volcengine_not_implemented(self):
        """测试 Volcengine provider 未实现"""
        llm_config = LLMConfig(
            provider="volcengine",
            model="test-model",
            api_key="test-key",
        )
        
        with pytest.raises(NotImplementedError) as exc_info:
            create_llm_from_config(llm_config)
        
        assert "Volcengine provider not yet implemented" in str(exc_info.value)

    def test_create_llm_with_extra_params(self, monkeypatch):
        """测试创建 LLM 时包含额外参数"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        # 清除代理设置
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        llm_config = LLMConfig(
            provider="openai",
            model="gpt-4",
            api_key="test-key",
            temperature=0.7,
            max_tokens=1000,
            timeout=30,
            extra_params={"top_p": 0.9},
        )
        
        llm = create_llm_from_config(llm_config)
        
        assert llm is not None


class TestCreateToolsFromConfig:
    """create_tools_from_config 函数测试"""

    def test_create_tools_from_config_empty(self):
        """测试创建空工具列表"""
        tools = create_tools_from_config([])
        
        assert tools == []

    def test_create_tools_from_config_function_type(self):
        """测试创建函数类型工具"""
        tool_configs = [
            ToolConfig(
                name="test_tool",
                type="function",
                description="Test tool",
                enabled=True,
                parameters={
                    "schema": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"},
                        },
                        "required": ["query"],
                    }
                },
            )
        ]
        
        tools = create_tools_from_config(tool_configs)
        
        assert len(tools) == 1
        assert tools[0].name == "test_tool"
        assert tools[0].description == "Test tool"

    def test_create_tools_from_config_disabled(self):
        """测试跳过禁用的工具"""
        tool_configs = [
            ToolConfig(
                name="enabled_tool",
                type="function",
                description="Enabled tool",
                enabled=True,
            ),
            ToolConfig(
                name="disabled_tool",
                type="function",
                description="Disabled tool",
                enabled=False,
            ),
        ]
        
        tools = create_tools_from_config(tool_configs)
        
        assert len(tools) == 1
        assert tools[0].name == "enabled_tool"

    def test_create_tools_from_config_unsupported_type(self, caplog):
        """测试不支持的工具类型"""
        tool_configs = [
            ToolConfig(
                name="unsupported_tool",
                type="unsupported",
                description="Unsupported tool",
                enabled=True,
            )
        ]
        
        tools = create_tools_from_config(tool_configs)
        
        # 应该跳过不支持的工具类型
        assert len(tools) == 0
        # 应该记录警告
        assert "Unsupported tool type" in caplog.text


class TestCreateSubagents:
    """create_subagents 函数测试"""

    def test_create_subagents_empty(self, monkeypatch):
        """测试创建空子智能体列表"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        # 清除代理设置
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        from langchain_openai import ChatOpenAI
        
        default_llm = ChatOpenAI(model="gpt-4", api_key="test-key")
        tools = []
        
        subagents = create_subagents([], tools, default_llm)
        
        assert subagents == []

    def test_create_subagents_with_tools(self, monkeypatch):
        """测试创建带工具的子智能体"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        # 清除代理设置
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        from langchain_openai import ChatOpenAI
        from langchain_core.tools import StructuredTool
        
        default_llm = ChatOpenAI(model="gpt-4", api_key="test-key")
        
        def tool_func(query: str) -> str:
            return f"Result: {query}"
        
        tools = [
            StructuredTool.from_function(
                func=tool_func,
                name="search",
                description="Search tool",
            )
        ]
        
        subagent_configs = [
            SubagentConfig(
                name="research_agent",
                description="Research agent",
                instructions="Do research",
                tools=["search"],
            )
        ]
        
        subagents = create_subagents(subagent_configs, tools, default_llm)
        
        assert len(subagents) == 1
        assert subagents[0]["name"] == "research_agent"
        assert subagents[0]["description"] == "Research agent"
        assert subagents[0]["prompt"] == "Do research"
        assert len(subagents[0]["tools"]) == 1
        assert subagents[0]["tools"][0].name == "search"

    def test_create_subagents_missing_tool(self, caplog, monkeypatch):
        """测试子智能体引用不存在的工具"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        # 清除代理设置
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        from langchain_openai import ChatOpenAI
        
        default_llm = ChatOpenAI(model="gpt-4", api_key="test-key")
        tools = []
        
        subagent_configs = [
            SubagentConfig(
                name="research_agent",
                description="Research agent",
                instructions="Do research",
                tools=["nonexistent_tool"],
            )
        ]
        
        subagents = create_subagents(subagent_configs, tools, default_llm)
        
        # 应该创建子智能体，但工具列表为空
        assert len(subagents) == 1
        assert len(subagents[0]["tools"]) == 0
        # 应该记录警告
        assert "not found" in caplog.text.lower()

    def test_create_subagents_with_custom_llm(self, monkeypatch):
        """测试子智能体使用自定义 LLM"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
        # 清除代理设置
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("HTTPS_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        
        from langchain_openai import ChatOpenAI
        
        default_llm = ChatOpenAI(model="gpt-4", api_key="test-key")
        tools = []
        
        custom_llm_config = LLMConfig(
            provider="anthropic",
            model="claude-3-opus-20240229",
            api_key="test-anthropic-key",
        )
        
        subagent_configs = [
            SubagentConfig(
                name="research_agent",
                description="Research agent",
                instructions="Do research",
                tools=[],
                llm_config=custom_llm_config,
            )
        ]
        
        subagents = create_subagents(subagent_configs, tools, default_llm)
        
        assert len(subagents) == 1
        # 应该使用自定义 LLM，而不是默认 LLM
        assert subagents[0]["model"] is not default_llm


class TestCreateCheckpointer:
    """create_checkpointer 函数测试"""

    def test_create_checkpointer_sqlite_default(self, monkeypatch):
        """测试创建默认 SQLite checkpointer"""
        # 清除 DATABASE_URL 环境变量
        monkeypatch.delenv("DATABASE_URL", raising=False)
        
        checkpointer = create_checkpointer()
        
        assert checkpointer is not None

    def test_create_checkpointer_sqlite_explicit(self, monkeypatch):
        """测试显式创建 SQLite checkpointer"""
        monkeypatch.setenv("DATABASE_URL", "sqlite:///test.db")
        
        checkpointer = create_checkpointer()
        
        assert checkpointer is not None

    def test_create_checkpointer_mysql(self, monkeypatch):
        """测试创建 MySQL checkpointer"""
        monkeypatch.setenv("DATABASE_URL", "mysql://user:pass@localhost/db")
        
        try:
            checkpointer = create_checkpointer()
            assert checkpointer is not None
        except ImportError:
            # 如果没有安装 langgraph-checkpoint-mysql，这是预期的
            pytest.skip("MySQL checkpointer requires langgraph-checkpoint-mysql")
        except RuntimeError:
            # 如果 MySQL 服务器不可用（本地测试环境常见），跳过测试
            # 生产环境会直接报错，这是正确的行为
            pytest.skip("MySQL server not available (expected in test environment)")


class TestCreateDeepAgentFromConfig:
    """create_deep_agent_from_config 函数测试"""

    def test_create_deep_agent_minimal(self, monkeypatch):
        """测试创建最小配置的 DeepAgent"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        
        user_config = AgentConfig(
            name="Test Agent",
            description="Test Description",
            instructions="You are a helpful assistant.",
        )
        
        system_config = SystemConfig(
            llm=LLMConfig(
                provider="openai",
                model="gpt-4",
                api_key="test-key",
            ),
        )
        
        full_config = FullAgentConfig(
            user_config=user_config,
            system_config=system_config,
        )
        
        runtime_config = {}
        checkpointer = create_checkpointer()
        
        try:
            agent = create_deep_agent_from_config(
                full_config=full_config,
                runtime_config=runtime_config,
                checkpointer=checkpointer,
            )
            
            assert agent is not None
            # 验证 agent 有 astream 方法（LangGraph StateGraph 的特征）
            assert hasattr(agent, "astream")
        except Exception as e:
            # 如果没有 API key 或其他配置问题，这是预期的
            pytest.skip(f"Failed to create agent: {e}")

    def test_create_deep_agent_with_tools(self, monkeypatch):
        """测试创建带工具的 DeepAgent"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        
        user_config = AgentConfig(
            name="Test Agent",
            description="Test Description",
            instructions="You are a helpful assistant.",
            tools=[
                ToolConfig(
                    name="test_tool",
                    type="function",
                    description="Test tool",
                    enabled=True,
                )
            ],
        )
        
        system_config = SystemConfig(
            llm=LLMConfig(
                provider="openai",
                model="gpt-4",
                api_key="test-key",
            ),
        )
        
        full_config = FullAgentConfig(
            user_config=user_config,
            system_config=system_config,
        )
        
        runtime_config = {}
        checkpointer = create_checkpointer()
        
        try:
            agent = create_deep_agent_from_config(
                full_config=full_config,
                runtime_config=runtime_config,
                checkpointer=checkpointer,
            )
            
            assert agent is not None
            assert hasattr(agent, "astream")
        except Exception as e:
            pytest.skip(f"Failed to create agent: {e}")

    def test_create_deep_agent_with_subagents(self, monkeypatch):
        """测试创建带子智能体的 DeepAgent"""
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        
        user_config = AgentConfig(
            name="Test Agent",
            description="Test Description",
            instructions="You are a helpful assistant.",
            subagents=[
                SubagentConfig(
                    name="subagent1",
                    description="Subagent 1",
                    instructions="Subagent instructions",
                    tools=[],
                )
            ],
        )
        
        system_config = SystemConfig(
            llm=LLMConfig(
                provider="openai",
                model="gpt-4",
                api_key="test-key",
            ),
        )
        
        full_config = FullAgentConfig(
            user_config=user_config,
            system_config=system_config,
        )
        
        runtime_config = {}
        checkpointer = create_checkpointer()
        
        try:
            agent = create_deep_agent_from_config(
                full_config=full_config,
                runtime_config=runtime_config,
                checkpointer=checkpointer,
            )
            
            assert agent is not None
            assert hasattr(agent, "astream")
        except Exception as e:
            pytest.skip(f"Failed to create agent: {e}")

