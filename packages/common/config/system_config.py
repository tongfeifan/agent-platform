import os
from typing import Any, Dict

from packages.common.schemas.agent_config import LLMConfig, SystemConfig


def _get_default_llm_config() -> Dict[str, Any]:
    """获取系统默认LLM配置（每次调用时重新读取环境变量）"""
    return {
        "provider": os.getenv("DEFAULT_LLM_PROVIDER", "openai"),
        "model": os.getenv("DEFAULT_LLM_MODEL", "gpt-4"),
        "api_key": os.getenv("DEFAULT_LLM_API_KEY"),  # 从环境变量读取，如果没有则为None
        "temperature": 0.7,
        "max_tokens": None,
        "timeout": None,
        "extra_params": {},
    }


def get_system_config() -> SystemConfig:
    """根据策略生成系统配置（每次调用时重新读取环境变量）"""
    llm_config_dict = _get_default_llm_config()
    llm_config = LLMConfig(
        provider=llm_config_dict["provider"],
        model=llm_config_dict["model"],
        api_key=llm_config_dict["api_key"],
        temperature=llm_config_dict["temperature"],
        max_tokens=llm_config_dict["max_tokens"],
        timeout=llm_config_dict["timeout"],
        extra_params=llm_config_dict["extra_params"],
    )
    
    return SystemConfig(
        llm=llm_config,
        enable_file_system=False,  # 默认禁用文件系统访问
    )

