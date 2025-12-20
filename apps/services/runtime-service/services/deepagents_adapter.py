import logging
import os
from typing import Any

from langchain_core.tools import StructuredTool
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.sqlite import SqliteSaver
from sqlalchemy import create_engine

from packages.common.schemas.agent_config import (
    FullAgentConfig,
    LLMConfig,
    SubagentConfig,
    ToolConfig,
)

# 初始化 LangSmith tracing（如果配置了环境变量）
def _init_langsmith_tracing() -> None:
    """初始化 LangSmith tracing
    
    如果设置了 LANGCHAIN_API_KEY 和 LANGCHAIN_TRACING_V2=true，
    则自动启用 LangSmith tracing。
    
    注意：环境变量已经在 main.py 中通过 load_env() 加载，
    这里只需要检查并记录状态即可。LangChain 会自动读取这些环境变量。
    """
    langchain_api_key = os.getenv("LANGCHAIN_API_KEY")
    langchain_tracing = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
    
    logger = logging.getLogger(__name__)
    
    if langchain_api_key and langchain_tracing:
        logger.info("LangSmith tracing enabled")
        if os.getenv("LANGCHAIN_PROJECT"):
            logger.info(f"LangSmith project: {os.getenv('LANGCHAIN_PROJECT')}")
    else:
        logger.debug("LangSmith tracing disabled (set LANGCHAIN_API_KEY and LANGCHAIN_TRACING_V2=true to enable)")

# 在模块加载时初始化 LangSmith tracing
_init_langsmith_tracing()


def create_llm_from_config(llm_config: LLMConfig) -> Any:
    """根据 LLMConfig 创建 LangChain LLM 实例"""
    provider_upper = llm_config.provider.upper()
    
    # 优先使用配置中的 api_key，其次尝试从环境变量读取 API_KEY 或 AUTH_TOKEN
    api_key = llm_config.api_key
    if not api_key:
        # 先尝试读取 API_KEY，如果没有则尝试 AUTH_TOKEN（用于第三方服务）
        api_key = os.getenv(f"{provider_upper}_API_KEY") or os.getenv(f"{provider_upper}_AUTH_TOKEN")
    
    if not api_key:
        raise ValueError(f"API key or auth token not found for provider: {llm_config.provider}")
    
    common_params = {
        "temperature": llm_config.temperature,
        "model": llm_config.model,
    }
    
    if llm_config.max_tokens:
        common_params["max_tokens"] = llm_config.max_tokens
    
    if llm_config.timeout:
        common_params["timeout"] = llm_config.timeout
    
    # 合并额外参数
    common_params.update(llm_config.extra_params)
    
    # 这里不再重复清理代理配置：
    # - 启动阶段已通过 main.py 做过一次全局清理
    # - 运行时如果仍有代理相关错误，由上层统一处理并清理环境变量
    if llm_config.provider.lower() == "openai":
        # 支持自定义 OpenAI base_url
        base_url = os.getenv("OPENAI_BASE_URL")
        if base_url:
            common_params["base_url"] = base_url
        return ChatOpenAI(api_key=api_key, **common_params)
    elif llm_config.provider.lower() == "anthropic":
        # 支持自定义 Anthropic base_url（用于第三方服务）
        base_url = os.getenv("ANTHROPIC_BASE_URL")
        if base_url:
            common_params["base_url"] = base_url
        
        # 标准方式：将 token 作为 api_key 传入
        # 大多数第三方 Anthropic 兼容服务使用 x-api-key header，直接将 token 传入即可
        return ChatAnthropic(api_key=api_key, **common_params)
    elif llm_config.provider.lower() == "volcengine":
        # TODO: 实现 Volcengine 集成
        raise NotImplementedError("Volcengine provider not yet implemented")
    else:
        raise ValueError(f"Unsupported LLM provider: {llm_config.provider}")


def create_subagents(
    subagent_configs: list[SubagentConfig],
    all_tools: list[Any],
    default_llm: Any,
) -> list[dict[str, Any]]:
    """从配置创建子智能体列表
    
    返回符合 deepagents SubAgent 格式的字典列表
    """
    subagents: list[dict[str, Any]] = []
    
    # 创建工具名称到工具的映射
    tool_map: dict[str, Any] = {tool.name: tool for tool in all_tools}
    
    for subagent_config in subagent_configs:
        # 根据工具名称列表获取实际工具对象
        subagent_tools: list[Any] = []
        for tool_name in subagent_config.tools:
            if tool_name in tool_map:
                subagent_tools.append(tool_map[tool_name])
            else:
                logger = logging.getLogger(__name__)
                logger.warning(f"Tool '{tool_name}' not found for subagent '{subagent_config.name}'")
        
        # 创建子智能体的 LLM（如果指定了，否则使用默认 LLM）
        subagent_llm = default_llm
        if subagent_config.llm_config:
            subagent_llm = create_llm_from_config(subagent_config.llm_config)
        
        # 构建子智能体配置
        subagent: dict[str, Any] = {
            "name": subagent_config.name,
            "description": subagent_config.description,
            "prompt": subagent_config.instructions,
            "tools": subagent_tools,
            "model": subagent_llm,
        }
        
        subagents.append(subagent)
    
    return subagents


def create_checkpointer() -> Any:
    """创建 checkpointer，根据环境选择 SQLite 或 PostgreSQL
    
    注意：SqliteSaver.from_conn_string() 返回一个 context manager。
    为了在整个 agent 生命周期内保持 checkpointer 打开，我们需要使用 context manager。
    但由于 create_deep_agent 需要直接使用 checkpointer 对象，我们使用 MemorySaver 作为替代。
    如果需要持久化，可以考虑使用全局的 checkpointer 实例。
    """
    database_url = os.getenv("DATABASE_URL")
    
    if database_url is None or database_url.startswith("sqlite"):
        # 开发环境：使用 MemorySaver（内存存储，不持久化）
        # 如果需要持久化，可以使用 SqliteSaver，但需要管理 context manager 的生命周期
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()
    else:
        # 生产环境：使用 PostgreSQL（延迟导入，避免在没有 psycopg 时出错）
        try:
            from langgraph.checkpoint.postgres import PostgresSaver
        except ImportError as e:
            raise ImportError(
                "PostgreSQL checkpointer requires psycopg. "
                "Install it with: uv pip install psycopg-binary"
            ) from e
        
        engine = create_engine(database_url, pool_pre_ping=True)
        return PostgresSaver(engine)


def create_tools_from_config(tool_configs: list[ToolConfig]) -> list[Any]:
    """将 ToolConfig 转换为 deepagents 可用的工具"""
    tools: list[Any] = []
    
    for tool_config in tool_configs:
        if not tool_config.enabled:
            continue
        
        # 根据工具类型创建不同的工具
        if tool_config.type == "function":
            # 对于函数类型工具，需要从 parameters 中提取函数定义
            # 这里创建一个通用的结构化工具
            def create_tool_func(config: ToolConfig):
                """动态创建工具函数"""
                def tool_func(**kwargs: Any) -> str:
                    """执行工具函数"""
                    # 这里应该根据实际需求调用相应的函数
                    # 目前返回一个占位实现
                    return f"Tool {config.name} executed with parameters: {kwargs}"
                
                tool_func.__name__ = config.name
                tool_func.__doc__ = config.description or f"Tool: {config.name}"
                return tool_func
            
            tool_func = create_tool_func(tool_config)
            
            # 从 parameters 中提取 JSON Schema
            schema = tool_config.parameters.get("schema", {})
            if not schema:
                # 如果没有提供 schema，创建一个基本的
                schema = {
                    "type": "object",
                    "properties": {},
                    "required": [],
                }
            
            # 使用 StructuredTool 创建工具
            langchain_tool = StructuredTool.from_function(
                func=tool_func,
                name=tool_config.name,
                description=tool_config.description or f"Tool: {tool_config.name}",
                args_schema=None,  # 可以进一步实现 schema 解析
            )
            tools.append(langchain_tool)
        else:
            # 对于其他类型的工具，记录警告并跳过
            logger = logging.getLogger(__name__)
            logger.warning(f"Unsupported tool type: {tool_config.type} for tool: {tool_config.name}")
    
    return tools


def create_deep_agent_from_config(
    full_config: FullAgentConfig,
    runtime_config: dict[str, Any],
    checkpointer: Any,
) -> Any:
    """从配置创建 DeepAgent 实例（使用 deepagents 库）"""
    from deepagents import create_deep_agent
    
    user_config = full_config.user_config
    system_config = full_config.system_config
    
    # 创建 LLM
    llm = create_llm_from_config(system_config.llm)
    
    # 创建工具
    tools = create_tools_from_config(user_config.tools)
    
    # 构建 create_deep_agent 参数
    agent_kwargs = {
        "model": llm,
        "system_prompt": user_config.instructions,
        "checkpointer": checkpointer,
    }
    
    # 可选参数
    if tools:
        agent_kwargs["tools"] = tools
    
    # 创建子智能体
    if user_config.subagents:
        agent_kwargs["subagents"] = create_subagents(
            subagent_configs=user_config.subagents,
            all_tools=tools,
            default_llm=llm,
        )
    
    # 注意：create_deep_agent 返回的是编译的 LangGraph StateGraph
    # max_iterations 等配置可能需要通过其他方式设置
    # 文件系统和规划器是 deepagents 的内置功能，不需要单独配置
    
    return create_deep_agent(**agent_kwargs)

