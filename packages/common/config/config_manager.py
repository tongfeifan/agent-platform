from typing import Any, Dict, Optional

from pydantic import ValidationError

from packages.common.schemas.agent_config import AgentConfig, FullAgentConfig, LLMConfig, SystemConfig


def merge_configs(user_config: AgentConfig, system_config: SystemConfig) -> FullAgentConfig:
    """合并用户配置和系统配置为完整配置"""
    return FullAgentConfig(
        user_config=user_config,
        system_config=system_config,
    )


def extract_user_config(full_config: FullAgentConfig) -> AgentConfig:
    """从完整配置中提取用户配置"""
    return full_config.user_config


def extract_system_config(full_config: FullAgentConfig) -> SystemConfig:
    """从完整配置中提取系统配置"""
    return full_config.system_config


def serialize_full_config(full_config: Optional[FullAgentConfig]) -> Optional[Dict[str, Any]]:
    """序列化完整配置为字典（用于存储到数据库）"""
    if full_config is None:
        return None
    return full_config.model_dump()


def deserialize_full_config(config_data: Optional[Dict[str, Any]]) -> Optional[FullAgentConfig]:
    """反序列化配置（从数据库读取）"""
    if config_data is None:
        return None

    # New format
    try:
        return FullAgentConfig.model_validate(config_data)
    except ValidationError:
        pass

    # Backward-compat: legacy stored config could be a plain AgentConfig dict.
    # In that case, we reconstruct FullAgentConfig by attaching a default SystemConfig.
    try:
        user_config = AgentConfig.model_validate(config_data)
        from packages.common.config.system_config import get_system_config

        system_config = get_system_config()
        llm_obj: object | None = config_data.get("llm")
        if isinstance(llm_obj, dict):
            try:
                system_config = system_config.model_copy(update={"llm": LLMConfig.model_validate(llm_obj)})
            except ValidationError:
                pass
        enable_fs_obj: object | None = config_data.get("enable_file_system")
        if isinstance(enable_fs_obj, bool):
            system_config = system_config.model_copy(update={"enable_file_system": enable_fs_obj})
        return FullAgentConfig(user_config=user_config, system_config=system_config)
    except ValidationError:
        return None


