import os
import threading
import time
from collections import OrderedDict
from typing import Any, Optional


class AgentInstanceCache:
    """智能体实例缓存（本地内存，线程安全）
    
    缓存 key 包含 (agent_id, version, mode) 以支持版本管理和多模式运行
    """
    
    def __init__(self, max_size: int = 100, ttl_seconds: Optional[int] = None):
        """
        初始化缓存
        
        Args:
            max_size: 最大缓存数量（LRU 淘汰）
            ttl_seconds: 缓存过期时间（秒），None 表示不过期
        """
        # 缓存值结构: (instance, cache_timestamp, cached_version)
        # cache_timestamp: 缓存创建时间（Unix 时间戳）
        # cached_version: 缓存时的版本号（字符串，可选）
        self._cache: OrderedDict[tuple[int, str, str], tuple[Any, float, Optional[str]]] = OrderedDict()
        self._lock = threading.RLock()
        self._max_size = max_size
        self._ttl_seconds = ttl_seconds
    
    def _make_key(self, agent_id: int, version: Optional[str] = None, mode: str = "published") -> tuple[int, str, str]:
        """生成缓存 key
        
        Args:
            agent_id: Agent ID
            version: 版本号，None 表示使用 "draft"
            mode: 运行模式 ("published" 或 "debug")
            
        Returns:
            缓存 key 元组
        """
        version_str = version or "draft"
        return (agent_id, version_str, mode)
    
    def get(
        self,
        agent_id: int,
        version: Optional[str] = None,
        mode: str = "published",
        current_version: Optional[str] = None,
    ) -> Optional[Any]:
        """获取缓存的 Agent 实例
        
        Args:
            agent_id: Agent ID
            version: 版本号（用于缓存 key）
            mode: 运行模式
            current_version: 当前版本号，如果提供则进行校验
        
        Returns:
            缓存的实例，如果不存在或版本号不匹配则返回 None
        """
        key = self._make_key(agent_id, version, mode)
        with self._lock:
            if key not in self._cache:
                return None
            
            instance, cache_timestamp, cached_version = self._cache[key]
            
            # 检查是否过期（基于缓存创建时间）
            if self._ttl_seconds is not None:
                if time.time() - cache_timestamp > self._ttl_seconds:
                    del self._cache[key]
                    return None
            
            # 如果提供了当前版本号，进行校验
            if current_version is not None:
                # 如果缓存中没有版本号（旧缓存），视为不匹配
                if cached_version is None:
                    del self._cache[key]
                    return None
                
                # 如果当前版本号与缓存中的版本号不匹配，说明配置已更新
                if current_version != cached_version:
                    del self._cache[key]
                    return None
            
            # 移动到末尾（LRU）
            self._cache.move_to_end(key)
            return instance
    
    def set(
        self,
        agent_id: int,
        instance: Any,
        version: Optional[str] = None,
        mode: str = "published",
        cached_version: Optional[str] = None,
    ) -> None:
        """设置缓存的 Agent 实例
        
        Args:
            agent_id: Agent ID
            instance: Agent 实例
            version: 版本号（用于缓存 key）
            mode: 运行模式
            cached_version: 缓存时的版本号，用于后续校验
        """
        key = self._make_key(agent_id, version, mode)
        with self._lock:
            cache_timestamp = time.time()
            
            # 如果已存在，先删除
            if key in self._cache:
                del self._cache[key]
            
            # 如果超过最大大小，删除最旧的
            while len(self._cache) >= self._max_size:
                self._cache.popitem(last=False)
            
            # 添加新实例（包含版本号）
            self._cache[key] = (instance, cache_timestamp, cached_version)
            self._cache.move_to_end(key)
    
    def invalidate(self, agent_id: int, version: Optional[str] = None, mode: Optional[str] = None) -> None:
        """使特定智能体的缓存失效
        
        Args:
            agent_id: Agent ID
            version: 版本号，None 表示失效该 agent 的所有版本
            mode: 运行模式，None 表示失效该 agent 的所有模式
        """
        with self._lock:
            if version is None or mode is None:
                # 删除该 agent_id 的所有缓存
                keys_to_delete = [k for k in self._cache.keys() if k[0] == agent_id]
                if version is not None:
                    keys_to_delete = [k for k in keys_to_delete if k[1] == version]
                if mode is not None:
                    keys_to_delete = [k for k in keys_to_delete if k[2] == mode]
                for key in keys_to_delete:
                    del self._cache[key]
            else:
                # 删除特定的缓存
                key = self._make_key(agent_id, version, mode)
                if key in self._cache:
                    del self._cache[key]
    
    def clear(self) -> None:
        """清空所有缓存"""
        with self._lock:
            self._cache.clear()
    
    def size(self) -> int:
        """获取当前缓存大小"""
        with self._lock:
            return len(self._cache)


# 全局缓存实例
_global_cache: Optional[AgentInstanceCache] = None
_cache_lock = threading.Lock()


def get_cache() -> AgentInstanceCache:
    """获取全局缓存实例（单例模式）"""
    global _global_cache
    if _global_cache is None:
        with _cache_lock:
            if _global_cache is None:
                max_size = int(os.getenv("AGENT_CACHE_MAX_SIZE", "100"))
                ttl_seconds = os.getenv("AGENT_CACHE_TTL_SECONDS")
                ttl = int(ttl_seconds) if ttl_seconds else None
                _global_cache = AgentInstanceCache(max_size=max_size, ttl_seconds=ttl)
    return _global_cache

