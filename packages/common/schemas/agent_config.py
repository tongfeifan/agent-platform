from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from packages.common.schemas.base import BaseSchema


class LLMConfig(BaseSchema):
    """LLM 配置"""

    provider: str  # "openai", "anthropic", "volcengine" 等
    model: str  # "gpt-4", "claude-3-opus" 等
    api_key: Optional[str] = None  # 敏感信息，可能需要单独存储
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = None
    timeout: Optional[int] = None
    # 其他 LLM 特定配置
    extra_params: Dict[str, Any] = Field(default_factory=dict)


class ToolConfig(BaseSchema):
    """工具配置"""

    name: str
    type: str  # "function", "api", "file_system" 等
    description: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class SubagentConfig(BaseSchema):
    """子智能体配置"""

    name: str
    description: str
    instructions: str
    tools: List[str] = Field(default_factory=list)  # 工具名称列表
    llm_config: Optional[LLMConfig] = None  # 可选，继承主智能体配置


class AgentConfig(BaseSchema):
    """智能体配置（仅用户可配置部分）"""

    tools: List[ToolConfig] = Field(default_factory=list)
    instructions: str  # 系统提示词/指令
    description: str  # 智能体描述
    name: str  # 智能体名称
    subagents: List[SubagentConfig] = Field(default_factory=list)


class SystemConfig(BaseSchema):
    """系统配置（系统内部管理，用户不可配置）"""

    llm: LLMConfig  # 系统管理的LLM配置
    enable_file_system: bool = False  # 系统控制的文件系统访问


class FullAgentConfig(BaseSchema):
    """完整智能体配置（包含用户配置和系统配置）"""

    user_config: AgentConfig  # 用户可配置部分
    system_config: SystemConfig  # 系统管理部分

