from typing import Any, Dict, Optional

from packages.common.schemas.agent_config import AgentConfig, FullAgentConfig, SystemConfig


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
    
    # 兼容旧格式：如果config_data是旧的AgentConfig格式（包含llm字段），需要迁移
    if "user_config" not in config_data and "system_config" not in config_data:
        # 旧格式，需要迁移
        # 这里暂时返回None，让调用方处理迁移逻辑
        # 或者可以在这里实现自动迁移
        return None
    
    return FullAgentConfig.model_validate(config_data)




