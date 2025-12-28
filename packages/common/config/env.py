"""
环境变量管理模块

从 packages/common/.env 文件加载环境变量
"""
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


def load_env() -> None:
    """
    加载环境变量文件
    
    从 packages/common/.env 文件加载环境变量。
    如果文件不存在，不会报错，继续使用系统环境变量。
    """
    # 获取当前文件所在目录
    current_file = Path(__file__).resolve()
    # packages/common/config/env.py -> packages/common/config -> packages/common
    common_package_dir = current_file.parent.parent
    env_file = common_package_dir / ".env"
    
    # 加载 .env 文件（如果存在）
    if env_file.exists():
        load_dotenv(dotenv_path=env_file, override=False)
    else:
        # 如果 .env 文件不存在，尝试从项目根目录加载
        # packages/common -> packages -> 项目根目录
        project_root = common_package_dir.parent.parent
        root_env_file = project_root / ".env"
        if root_env_file.exists():
            load_dotenv(dotenv_path=root_env_file, override=False)


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    获取环境变量值
    
    Args:
        key: 环境变量键名
        default: 默认值（如果环境变量不存在）
    
    Returns:
        环境变量的值，如果不存在则返回默认值
    """
    return os.getenv(key, default)


def get_env_bool(key: str, default: bool = False) -> bool:
    """
    获取布尔类型的环境变量值
    
    Args:
        key: 环境变量键名
        default: 默认值
    
    Returns:
        布尔值
    """
    value = os.getenv(key)
    if value is None:
        return default
    return value.lower() in ("true", "1", "yes", "on")


def get_env_int(key: str, default: Optional[int] = None) -> Optional[int]:
    """
    获取整数类型的环境变量值
    
    Args:
        key: 环境变量键名
        default: 默认值
    
    Returns:
        整数值，如果无法转换则返回默认值
    """
    value = os.getenv(key)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def get_cloudbase_env() -> str:
    """
    获取 CloudBase 环境 ID
    
    Returns:
        CloudBase 环境 ID
    
    Raises:
        ValueError: 如果环境变量未设置
    """
    env = get_env("CLOUDBASE_ENV")
    if not env:
        raise ValueError("CLOUDBASE_ENV environment variable is required")
    return env


def get_cloudbase_region() -> str:
    """
    获取 CloudBase 地域
    
    Returns:
        CloudBase 地域，默认为 ap-shanghai
    """
    return get_env("CLOUDBASE_REGION", "ap-shanghai")

