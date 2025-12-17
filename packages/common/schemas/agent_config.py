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

    llm: LLMConfig
    tools: List[ToolConfig] = Field(default_factory=list)
    instructions: str  # 系统提示词/指令
    subagents: List[SubagentConfig] = Field(default_factory=list)

    # 用户可选的配置
    enable_file_system: bool = False  # 是否启用文件系统访问

    # 其他用户自定义元数据
    metadata: Dict[str, Any] = Field(default_factory=dict)

