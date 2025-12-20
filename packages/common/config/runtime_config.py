from typing import Any, Dict

from packages.common.schemas.agent_config import FullAgentConfig


class RuntimeConfig:
    """运行时配置（系统内部管理，不暴露给用户）"""

    # 默认运行时配置
    DEFAULT_CONFIG: Dict[str, Any] = {
        "max_iterations": 50,  # 最大迭代次数
        "memory_config": {
            "type": "conversation_buffer",
            "max_token_limit": 2000,
        },
        "planning_config": {
            "enabled": True,
            "strategy": "hierarchical",  # 或 "sequential"
        },
        "error_handling": {
            "max_retries": 3,
            "retry_delay": 1.0,
        },
        "timeout": {
            "total": 300,  # 总超时时间（秒）
            "per_tool": 30,  # 每个工具调用超时
        },
    }

    @classmethod
    def get_runtime_config(cls, full_config: FullAgentConfig) -> Dict[str, Any]:
        """根据完整智能体配置生成运行时配置"""
        runtime_config = cls.DEFAULT_CONFIG.copy()
        
        system_config = full_config.system_config
        user_config = full_config.user_config

        # 可以根据系统配置调整运行时配置
        # 例如：如果启用了文件系统，可能需要调整内存配置
        if system_config.enable_file_system:
            runtime_config["memory_config"]["max_token_limit"] = 4000

        # 如果有很多子智能体，可能需要增加迭代次数
        if len(user_config.subagents) > 3:
            runtime_config["max_iterations"] = 100

        return runtime_config




