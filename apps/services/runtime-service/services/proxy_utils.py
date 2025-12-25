"""代理配置工具模块

职责：
- 代理配置验证
- 清理无效代理配置
- 清除所有代理配置
"""

import logging
import os

logger = logging.getLogger(__name__)

# 代理环境变量键名列表
PROXY_ENV_KEYS = [
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "http_proxy",
    "https_proxy",
    "ALL_PROXY",
    "all_proxy",
]


def is_valid_proxy(proxy_value: str) -> bool:
    """检查代理配置格式是否正确
    
    Args:
        proxy_value: 代理配置值，格式如 http://host:port 或 host:port
    
    Returns:
        bool: 如果代理配置格式正确返回 True，否则返回 False
    """
    if not proxy_value:
        return False
    
    try:
        from urllib.parse import urlparse
        
        # 如果包含协议前缀，使用 urlparse 解析
        if "://" in proxy_value:
            parsed = urlparse(proxy_value)
            # 检查是否有有效的 hostname
            if not parsed.hostname:
                return False
            # 检查端口号是否有效
            if parsed.port is not None:
                # urlparse 已经验证了端口号是数字
                if parsed.port < 1 or parsed.port > 65535:
                    return False
        else:
            # 没有协议前缀，手动解析 host:port 格式
            if ":" in proxy_value:
                parts = proxy_value.split(":", 1)
                if len(parts) != 2:
                    return False
                host, port = parts
                # 检查 host 是否为空
                if not host or not host.strip():
                    return False
                # 检查 host 是否包含无效字符（如 '78900.1' 这种格式）
                # 有效的 host 应该是 IP 地址或域名
                host = host.strip()
                # 如果 host 包含多个点分隔的数字（如 78900.1），可能是格式错误
                if host.replace(".", "").isdigit():
                    # 检查是否是有效的 IP 地址格式（最多 4 个数字段，每段 0-255）
                    ip_parts = host.split(".")
                    if len(ip_parts) > 4:
                        return False
                    for part in ip_parts:
                        if not part.isdigit():
                            return False
                        if int(part) > 255:
                            return False
                # 检查端口号是否全是数字且在有效范围内
                if not port.isdigit():
                    return False
                port_num = int(port)
                if port_num < 1 or port_num > 65535:
                    return False
            else:
                # 没有端口号，只有 host，也是有效的
                if not proxy_value.strip():
                    return False
    except Exception:
        # 解析失败，认为无效
        return False
    
    return True


def clean_invalid_proxies(
    proxy_keys: list[str] | None = None,
    use_logger: bool = True,
) -> int:
    """清理无效的代理配置
    
    Args:
        proxy_keys: 要检查的代理环境变量键名列表，如果为 None 则使用默认列表
        use_logger: 是否使用 logger 记录警告信息，如果为 False 则使用 print
    
    Returns:
        int: 清理的代理配置数量
    """
    if proxy_keys is None:
        proxy_keys = PROXY_ENV_KEYS
    
    cleaned_count = 0
    for key in proxy_keys:
        proxy_value = os.environ.get(key)
        if proxy_value and not is_valid_proxy(proxy_value):
            # 格式错误的代理配置，清除它
            os.environ.pop(key, None)
            cleaned_count += 1
            message = f"Removed invalid proxy configuration: {key}={proxy_value}"
            if use_logger:
                logger.warning(message)
            else:
                print(f"Warning: {message}")
    
    return cleaned_count


def clear_all_proxies(
    proxy_keys: list[str] | None = None,
    use_logger: bool = True,
) -> int:
    """清除所有代理配置（无论是否有效）
    
    Args:
        proxy_keys: 要清除的代理环境变量键名列表，如果为 None 则使用默认列表
        use_logger: 是否使用 logger 记录信息，如果为 False 则使用 print
    
    Returns:
        int: 清除的代理配置数量
    """
    if proxy_keys is None:
        proxy_keys = PROXY_ENV_KEYS
    
    cleared_count = 0
    for key in proxy_keys:
        if key in os.environ:
            os.environ.pop(key, None)
            cleared_count += 1
    
    if cleared_count > 0:
        message = f"Cleared {cleared_count} proxy configuration(s)"
        if use_logger:
            logger.warning(message)
        else:
            print(f"Warning: {message}")
    
    return cleared_count

