from packages.common.config.config_manager import (
    deserialize_full_config,
    extract_system_config,
    extract_user_config,
    merge_configs,
    serialize_full_config,
)
from packages.common.config.env import get_env, get_env_bool, get_env_int, load_env
from packages.common.config.runtime_config import RuntimeConfig
from packages.common.config.system_config import SystemConfig, get_system_config, _get_default_llm_config

# 为了向后兼容，提供一个函数来获取默认配置
def get_default_llm_config():
    """获取默认 LLM 配置（向后兼容函数）"""
    return _get_default_llm_config()

__all__ = [
    "SystemConfig",
    "get_default_llm_config",
    "get_system_config",
    "merge_configs",
    "extract_user_config",
    "extract_system_config",
    "serialize_full_config",
    "deserialize_full_config",
    "RuntimeConfig",
    "load_env",
    "get_env",
    "get_env_bool",
    "get_env_int",
]


